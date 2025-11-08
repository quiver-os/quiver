# Threadbare Feature Requirements: Functional Purity Analysis

**Date:** 2025-11-06
**Context:** Quiver has achieved complete purity verification - all morphisms are pure, TracedMorphisms are immutable, all categorical laws verified.

**Question:** How do we implement Threadbare's effectful requirements while preserving our hard-won referential transparency guarantees?

---

## Executive Summary: The Purity Problem

Threadbare needs **inherently effectful operations**:
- Neo4j writes mutate external state
- LLM calls are non-deterministic
- File I/O reads from filesystem
- Caching requires mutable state
- Rate limiting is time-dependent
- Batch processing coordinates effects

**Core Insight:** We cannot make these operations pure. But we CAN:
1. **Isolate effects** - Keep pure and effectful code separate
2. **Track effects at type level** - Make impurity explicit
3. **Defer execution** - Return descriptions of effects, not effects themselves
4. **Compose pure descriptions** - Build pure pipelines that describe effectful workflows

This is the **Haskell IO monad approach**: Pure functions produce IO actions. The runtime executes them.

---

## Current Quiver Purity Model

### What We've Achieved

**1. Immutable Morphisms**
```python
class Morphism:
    is_pure: bool = True  # Class-level declaration

    def execute_impl(self, data: S) -> T:
        # Pure morphisms: same input always produces same output
        # No mutation of inputs, no global state access
```

**2. Immutable TracedMorphisms**
```python
class TracedMorphism:
    def execute_stateful(self, x: Any) -> tuple[Any, "TracedMorphism"]:
        """Returns (output, new_morphism) - no mutation!"""
        y, new_state = self.inner.execute((x, self.state))
        return (y, self.with_state(new_state))  # New instance
```

**3. Effect Tracking**
```python
Transform.is_pure = True      # No side effects
APICall.is_pure = False        # Network I/O
DatabaseQuery.is_pure = False  # Database I/O
LLMPrompt.is_pure = False      # API call + non-deterministic
```

### What's Missing

**No type-level effect tracking.** Currently:
```python
# Purity is a boolean flag, not in the type system
f = Transform(...)  # is_pure = True
g = APICall(...)    # is_pure = False

# Composition doesn't track effects in types:
h = f >> g  # What is h.is_pure? (Should be False)
```

**No effect composition rules.** We need:
```python
pure >> pure = pure
pure >> effectful = effectful
effectful >> pure = effectful
effectful >> effectful = effectful
```

**No execution deferral.** Currently morphisms execute immediately:
```python
result = morphism.execute(data)  # Executes NOW, not later
```

---

## Proposed Effect System: Layered Architecture

### Layer 1: Effect-Tracked Morphisms

Add an **Effect** type parameter to morphisms:

```python
from typing import Generic, TypeVar
from enum import Enum

class Effect(Enum):
    """Effect kinds in Quiver."""
    PURE = "pure"           # No side effects
    IO = "io"               # File system I/O
    NETWORK = "network"     # HTTP calls, APIs
    DATABASE = "database"   # Database reads/writes
    RANDOM = "random"       # Non-deterministic
    TIME = "time"           # Time-dependent
    STATE = "state"         # Mutable state access

E = TypeVar("E", bound=Effect)

class Morphism(Generic[S, T, E]):
    """
    Morphism with effect tracking.

    Type signature: S --[E]--> T
    - S: Source type
    - T: Target type
    - E: Effect type
    """
    effect: Effect

    def __rshift__(self, other: "Morphism[T, U, E2]") -> "Morphism[S, U, Effect]":
        """Composition propagates effects."""
        # Effect composition: least upper bound
        combined_effect = self.effect.combine(other.effect)
        return ComposedMorphism(self, other, effect=combined_effect)
```

**Effect Composition Laws:**
```python
class Effect(Enum):
    def combine(self, other: "Effect") -> "Effect":
        """Least upper bound of effects (lattice structure)."""
        if self == Effect.PURE:
            return other
        if other == Effect.PURE:
            return self
        # Both effectful: return most general effect
        # For simplicity: any effectful + effectful = mixed
        return max(self, other, key=lambda e: e.value)

# Examples:
PURE.combine(PURE) == PURE
PURE.combine(IO) == IO
IO.combine(NETWORK) == max(IO, NETWORK)  # Both effectful
```

### Layer 2: Deferred Execution (IO Monad Pattern)

Separate **description** from **execution**:

```python
class IO(Generic[T]):
    """
    Deferred effectful computation.

    An IO[T] is a DESCRIPTION of how to compute a T with side effects.
    It's a pure value until you call run().
    """

    def __init__(self, action: Callable[[], T]):
        self._action = action  # Not executed yet!

    def run(self) -> T:
        """Execute the effect (impure boundary)."""
        return self._action()

    def map(self, f: Callable[[T], U]) -> "IO[U]":
        """Functor: map over the result (still pure!)."""
        return IO(lambda: f(self._action()))

    def flat_map(self, f: Callable[[T], "IO[U]"]) -> "IO[U]":
        """Monad: sequence effects (still pure!)."""
        return IO(lambda: f(self._action()).run())

    def __rshift__(self, other: "IO[U]") -> "IO[U]":
        """Sequence two effects (syntactic sugar for flat_map)."""
        return self.flat_map(lambda _: other)
```

**Key insight:** Composing IO actions is PURE. Only `run()` is impure.

```python
# This is PURE - just builds a description:
action = IO(lambda: read_file("data.txt"))
processed = action.map(lambda text: text.upper())
saved = processed.flat_map(lambda text: IO(lambda: write_file("out.txt", text)))

# This is IMPURE - actually executes:
saved.run()  # NOW the files are read/written
```

### Layer 3: Morphisms Return IO Actions

Effectful morphisms return IO actions instead of executing directly:

```python
class EffectfulMorphism(Morphism[S, T, Effect]):
    """Base class for morphisms with effects."""

    def execute_impl(self, data: S) -> IO[T]:
        """
        Return an IO action, don't execute it!

        This keeps the morphism pure - it just DESCRIBES an effect.
        """
        pass

# Example: Database query
class PostgresQuery(EffectfulMorphism[UserId, User, Effect.DATABASE]):
    effect = Effect.DATABASE

    def execute_impl(self, user_id: UserId) -> IO[User]:
        """Returns IO action describing the query."""
        return IO(lambda: self._do_query(user_id))

    def _do_query(self, user_id: UserId) -> User:
        """The actual impure operation."""
        conn = psycopg2.connect(self.connection_string)
        cursor = conn.cursor()
        cursor.execute(self.query, {"user_id": user_id})
        return cursor.fetchone()

# Usage:
query = PostgresQuery(...)
action = query.execute(123)  # PURE - returns IO[User]
user = action.run()           # IMPURE - executes query
```

**Composition is still pure:**
```python
fetch_user: Morphism[UserId, User, DATABASE]
transform: Morphism[User, UserDTO, PURE]
store: Morphism[UserDTO, None, DATABASE]

# Compose morphisms (PURE):
pipeline = fetch_user >> transform >> store

# Execute pipeline (IMPURE):
action = pipeline.execute(user_id)  # Returns IO[None]
action.run()  # Actually runs the pipeline
```

---

## Feature-by-Feature Purity Analysis

### 1. Neo4j Connector (Tier 1) - EFFECTFUL

**Purity Assessment:** IMPURE - writes mutate database state

**Violations:**
- Cypher CREATE/MERGE mutates graph
- Reads depend on current database state
- Transaction commits are side effects

**Design:**

```python
class Effect(Enum):
    GRAPH_DB = "graph_db"  # Add graph database effect

class Neo4jQuery(EffectfulMorphism[Input, Output, Effect.GRAPH_DB]):
    """
    Neo4j query morphism with effect tracking.

    Type: Input --[GRAPH_DB]--> Output
    """
    effect = Effect.GRAPH_DB

    def __init__(
        self,
        cypher: str,
        dom: DataType,
        cod: DataType,
        connection: Neo4jConnection,
    ):
        super().__init__(f"neo4j_query", dom, cod)
        self.cypher = cypher
        self.connection = connection

    def execute_impl(self, data: Input) -> IO[Output]:
        """Return IO action describing the query."""
        return IO(lambda: self._execute_query(data))

    def _execute_query(self, data: Input) -> Output:
        """Actual impure query execution."""
        with self.connection.session() as session:
            result = session.run(self.cypher, **data)
            return result.single()

# Usage (pure composition):
create_node = Neo4jQuery(
    cypher="CREATE (o:Organization {name: $name}) RETURN o",
    dom=OrgName,
    cod=GraphNode,
    connection=neo4j_conn
)

pipeline = fetch_from_postgres >> transform >> create_node

# Execution (impure boundary):
action = pipeline.execute(org_data)  # Pure - returns IO[GraphNode]
result = action.run()                 # Impure - mutates Neo4j
```

**Transaction Support:**

```python
class Neo4jTransaction:
    """
    Transactional context for Neo4j operations.

    Collects multiple IO actions and executes them atomically.
    """

    def __init__(self, connection: Neo4jConnection):
        self.connection = connection
        self.actions: list[IO] = []

    def add(self, action: IO[T]) -> IO[T]:
        """Add action to transaction (pure)."""
        self.actions.append(action)
        return action

    def commit(self) -> IO[None]:
        """Return IO action that commits the transaction."""
        def run_transaction():
            with self.connection.session() as session:
                with session.begin_transaction() as tx:
                    results = []
                    for action in self.actions:
                        results.append(action.run())
                    tx.commit()
                    return results
        return IO(run_transaction)

# Usage:
tx = Neo4jTransaction(neo4j_conn)
create_org = tx.add(create_org_query.execute(org_data))
create_rel = tx.add(create_rel_query.execute(rel_data))
commit_action = tx.commit()

# Execute atomically:
commit_action.run()  # Both queries or neither
```

**Purity Guarantee:** The morphism itself is pure (referentially transparent). Calling `execute()` multiple times with same input returns equivalent IO actions. Only `run()` has side effects.

---

### 2. Conditional Morphisms (Tier 1) - PURE OR EFFECTFUL

**Purity Assessment:** Inherits purity from branches

**Violations:** None if branches are type-checked

**Design:**

```python
class Branch(Morphism[S, T, E]):
    """
    Conditional branching morphism.

    Type: S --[E]--> T where E is the least upper bound of all branch effects.
    """

    def __init__(
        self,
        condition: Callable[[S], str],
        branches: dict[str, Morphism[S, T, E]],
        dom: DataType,
        cod: DataType,
    ):
        # Compute combined effect (least upper bound)
        self.effect = Effect.PURE
        for branch in branches.values():
            self.effect = self.effect.combine(branch.effect)

        super().__init__("branch", dom, cod)
        self.condition = condition
        self.branches = branches

    def execute_impl(self, data: S) -> IO[T]:
        """
        Select branch and execute (pure selection, deferred execution).
        """
        # Selecting branch is pure:
        branch_key = self.condition(data)
        selected_branch = self.branches[branch_key]

        # Return IO action for selected branch:
        return selected_branch.execute(data)

# Example: Bill classification
classify_title: Morphism[Bill, Classification, NETWORK]  # LLM call
deep_classify: Morphism[Bill, Classification, NETWORK | IO]  # LLM + PDF
identity_class: Morphism[Classification, Classification, PURE]

router = Branch(
    condition=lambda c: c.confidence,
    branches={
        "high": identity_class,      # Pure path
        "low": deep_classify,         # Effectful path
    },
    dom=Classification,
    cod=Classification,
)

# router.effect = PURE.combine(NETWORK | IO) = NETWORK | IO
# Type system knows this morphism is effectful!
```

**Type Safety:**

```python
# All branches must have same output type:
Branch(
    condition=lambda x: "a" if x > 0 else "b",
    branches={
        "a": Morphism[int, str, PURE],
        "b": Morphism[int, int, PURE],  # TYPE ERROR: int != str
    }
)
```

**Purity Rules:**
```python
# All branches pure => conditional pure:
Branch({pure_a, pure_b, pure_c}) == PURE

# Any branch effectful => conditional effectful:
Branch({pure_a, effectful_b}) == EFFECTFUL

# Effect is union of all branch effects:
Branch({IO_branch, NETWORK_branch}) == IO | NETWORK
```

---

### 3. Batch Processing (Tier 1) - EFFECTFUL (TIME-DEPENDENT)

**Purity Assessment:** IMPURE - delays are time-dependent

**Violations:**
- `time.sleep()` depends on wall-clock time
- Rate limiting observes external clock
- Progress callbacks mutate state

**Design:**

```python
class Batch(EffectfulMorphism[list[S], list[T], Effect.TIME | Effect]):
    """
    Batch processing with rate limiting.

    Type: List[S] --[TIME | E]--> List[T]
    where E is the effect of the inner morphism.
    """

    def __init__(
        self,
        inner: Morphism[S, T, E],
        batch_size: int,
        delay_ms: int,
    ):
        # Effect is TIME (for delays) plus inner's effect:
        self.effect = Effect.TIME.combine(inner.effect)

        super().__init__(
            f"batch_{inner.name}",
            dom=DataType(f"List[{inner.dom.name}]"),
            cod=DataType(f"List[{inner.cod.name}]"),
        )
        self.inner = inner
        self.batch_size = batch_size
        self.delay_ms = delay_ms

    def execute_impl(self, items: list[S]) -> IO[list[T]]:
        """Return IO action for batched execution."""

        def run_batches():
            results = []
            for i in range(0, len(items), self.batch_size):
                batch = items[i:i + self.batch_size]

                # Execute inner morphism for each item:
                for item in batch:
                    action = self.inner.execute(item)
                    result = action.run()  # Execute effect
                    results.append(result)

                # Delay between batches (time effect):
                if i + self.batch_size < len(items):
                    time.sleep(self.delay_ms / 1000)

            return results

        return IO(run_batches)

# Usage:
classify_one: Morphism[Bill, Classification, NETWORK]
classify_batched = Batch(classify_one, batch_size=100, delay_ms=500)

# classify_batched.effect = TIME | NETWORK
# Type system knows this is time-dependent!

action = classify_batched.execute(bills)  # Pure
results = action.run()  # Impure - actually sleeps and calls API
```

**Rate Limiting (Time Effect):**

```python
class RateLimit:
    """
    Rate limiter with time-based effect.

    This is IMPURE because it observes the wall clock.
    """

    def __init__(self, max_requests: int, per_seconds: int):
        self.max_requests = max_requests
        self.per_seconds = per_seconds
        self._requests: list[float] = []  # Mutable state!

    def acquire(self) -> IO[None]:
        """Return IO action that acquires rate limit token."""

        def wait_if_needed():
            now = time.time()

            # Remove old requests:
            cutoff = now - self.per_seconds
            self._requests = [t for t in self._requests if t > cutoff]

            # Check if we need to wait:
            if len(self._requests) >= self.max_requests:
                oldest = self._requests[0]
                wait_time = self.per_seconds - (now - oldest)
                if wait_time > 0:
                    time.sleep(wait_time)

            # Record this request:
            self._requests.append(time.time())

        return IO(wait_if_needed)

# Usage in batch:
rate_limiter = RateLimit(max_requests=120, per_seconds=60)

def run_with_rate_limit(item):
    rate_limiter.acquire().run()  # Wait if needed
    return classify_one.execute(item).run()

# This is effectful (TIME + NETWORK):
action = IO(lambda: [run_with_rate_limit(b) for b in bills])
```

**Alternative: Explicitly Thread Time State**

For testability, we can thread time explicitly (pure!):

```python
class RateLimitState:
    """Immutable rate limit state."""
    requests: list[float]

    def can_proceed(self, current_time: float) -> bool:
        """Pure: check if request can proceed."""
        recent = [t for t in self.requests if t > current_time - self.per_seconds]
        return len(recent) < self.max_requests

    def record_request(self, current_time: float) -> "RateLimitState":
        """Pure: return new state with request recorded."""
        return RateLimitState(requests=[*self.requests, current_time])

# Pure rate-limited batch (thread time as input):
def rate_limited_batch(
    items: list[S],
    get_time: Callable[[], float],  # Inject time source
) -> IO[list[T]]:
    """Time effect isolated to get_time()."""
    state = RateLimitState(requests=[])
    results = []

    for item in items:
        current_time = get_time()  # Only impure operation

        if not state.can_proceed(current_time):
            time.sleep(...)  # Wait

        result = process(item)
        results.append(result)
        state = state.record_request(get_time())

    return results

# In production: use real time
action = IO(lambda: rate_limited_batch(items, time.time))

# In tests: use fake time (pure!)
fake_time = iter([0.0, 1.0, 2.0, ...]).__next__
results = rate_limited_batch(items, fake_time)  # Deterministic!
```

---

### 4. Vector Stores (Tier 2) - EFFECTFUL

**Purity Assessment:** IMPURE - database writes and reads

**Violations:**
- Embedding storage mutates database
- Similarity search reads database state
- Vector indexes are mutable

**Design:**

```python
class VectorStore(EffectfulMorphism):
    """
    Vector store operations with effect tracking.

    Effects: DATABASE (for pgvector) or NETWORK (for Pinecone/Chroma cloud).
    """

    def store_embedding(
        self,
        dom: DataType,
        cod: DataType,
    ) -> Morphism[tuple[str, list[float]], str, Effect.DATABASE]:
        """
        Create morphism to store embedding.

        Type: (Text, Embedding) --[DATABASE]--> EmbeddingId
        """
        return VectorStoreWrite(
            name="store_embedding",
            table=self.table,
            connection=self.connection,
            dom=dom,
            cod=cod,
        )

    def similarity_search(
        self,
        dom: DataType,
        cod: DataType,
        top_k: int = 5,
    ) -> Morphism[list[float], list[Match], Effect.DATABASE]:
        """
        Create morphism to search by similarity.

        Type: Embedding --[DATABASE]--> List[Match]
        """
        return VectorStoreSearch(
            name="similarity_search",
            table=self.table,
            connection=self.connection,
            top_k=top_k,
            dom=dom,
            cod=cod,
        )

# Example: Entity resolution pipeline
ai = OpenAI(api_key=...)
db = PostgresDB(connection_string=...)
vector_store = VectorStore(db, table="org_embeddings")

# Pure morphism definitions:
embed: Morphism[Text, Embedding, NETWORK] = ai.embedding(...)
store: Morphism[(Text, Embedding), EmbeddingId, DATABASE] = vector_store.store_embedding(...)
search: Morphism[Embedding, list[Match], DATABASE] = vector_store.similarity_search(...)

# Pure composition:
embed_and_store = (
    Transform(lambda text: (text, text)) >>  # Duplicate input
    (identity @ embed) >>                     # Parallel: keep text, compute embedding
    store                                     # Store both
)

find_similar = embed >> search

# embed_and_store.effect = NETWORK | DATABASE
# find_similar.effect = NETWORK | DATABASE

# Execution (impure):
action = embed_and_store.execute("Alliance Defending Freedom")
embedding_id = action.run()
```

**Cache Consistency Issue:**

Vector stores + caching is tricky:
```python
# If we cache similarity search results:
cached_search = search.with_cache(ttl=3600)

# Problem: Database may change, cache becomes stale!
# Solution: Tag-based invalidation (below)
```

---

### 5. PDF Loading (Tier 2) - EFFECTFUL

**Purity Assessment:** IMPURE - file I/O

**Violations:**
- File reads depend on filesystem state
- Files may change between reads
- File system is shared mutable state

**Design:**

```python
class PDFLoader(EffectfulMorphism[Path, Text, Effect.IO]):
    """
    PDF document loader with effect tracking.

    Type: Path --[IO]--> Text
    """
    effect = Effect.IO

    def execute_impl(self, pdf_path: Path) -> IO[Text]:
        """Return IO action to load PDF."""

        def load_pdf():
            with open(pdf_path, "rb") as f:
                pdf_bytes = f.read()

            # Parse PDF:
            parser = PDFParser(pdf_bytes)
            text = parser.extract_text()
            return text

        return IO(load_pdf)

# Usage in bill classification:
fetch_pdf: Morphism[BillId, Path, NETWORK]     # Download to temp file
parse_pdf: Morphism[Path, Text, IO]             # Read from filesystem
classify: Morphism[Text, Classification, NETWORK]  # LLM classification

deep_classify = fetch_pdf >> parse_pdf >> classify

# deep_classify.effect = NETWORK | IO
# Type system tracks multiple effects!

# Execution:
action = deep_classify.execute(bill_id)
classification = action.run()  # Downloads, reads, classifies
```

**Alternative: In-Memory Pipeline (More Pure)**

```python
# Avoid filesystem - work with bytes directly:
fetch_pdf_bytes: Morphism[BillId, bytes, NETWORK]
parse_pdf_bytes: Morphism[bytes, Text, PURE]  # Parsing is pure!
classify: Morphism[Text, Classification, NETWORK]

deep_classify = fetch_pdf_bytes >> parse_pdf_bytes >> classify

# deep_classify.effect = NETWORK (no IO effect!)
# More pure: only network effects, no filesystem dependency
```

**Lesson:** Minimize side effects by avoiding intermediate storage.

---

### 6. Streaming (Tier 2) - COMPLEX EFFECTS

**Purity Assessment:** DEPENDS on source and consumer

**Violations:**
- Stream sources are usually effectful (files, network, database)
- Stream processing can be pure (map, filter, fold)
- Stream sinks are effectful (write to database, file)

**Design:**

```python
class Stream(Generic[T, E]):
    """
    Lazy stream with effect tracking.

    A stream is a potentially infinite sequence with effects.
    Effects are deferred until the stream is consumed.
    """

    def __init__(self, source: Callable[[], Iterator[IO[T]]], effect: Effect):
        self._source = source
        self.effect = effect

    def map(self, f: Callable[[T], U]) -> "Stream[U, E]":
        """Pure transformation (functorial)."""
        def mapped_source():
            for item_action in self._source():
                # Map inside the IO:
                yield item_action.map(f)

        return Stream(mapped_source, self.effect)

    def filter(self, pred: Callable[[T], bool]) -> "Stream[T, E]":
        """Pure filtering."""
        def filtered_source():
            for item_action in self._source():
                # Filter inside the IO:
                def filtered():
                    item = item_action.run()
                    return item if pred(item) else None
                yield IO(filtered)

        return Stream(filtered_source, self.effect)

    def collect(self) -> IO[list[T]]:
        """Consume stream into a list (returns IO action)."""
        def run_stream():
            results = []
            for item_action in self._source():
                item = item_action.run()  # Execute effect
                if item is not None:
                    results.append(item)
            return results

        return IO(run_stream)

# Example: Stream bills from database
def fetch_bills_stream() -> Stream[Bill, Effect.DATABASE]:
    """Create stream of bills from database."""

    def source():
        # Lazy query - yields one bill at a time:
        cursor = db.execute("SELECT * FROM bills")
        for row in cursor:
            yield IO(lambda: Bill(**row))

    return Stream(source, Effect.DATABASE)

# Pure stream operations:
stream = (
    fetch_bills_stream()
    .filter(lambda b: "transgender" in b.title.lower())
    .map(lambda b: classify_title(b))
)

# stream.effect = DATABASE | NETWORK
# Nothing executed yet - stream is lazy!

# Consume stream (impure):
action = stream.collect()
results = action.run()  # NOW we query database and call LLM
```

**Async Streaming:**

```python
class AsyncStream(Generic[T, E]):
    """Async stream with effect tracking."""

    async def collect(self) -> IO[list[T]]:
        """Async consumption."""
        async def run_stream():
            results = []
            async for item_action in self._source():
                item = await item_action.run_async()
                results.append(item)
            return results

        return IO(run_stream)

# Usage:
stream = AsyncStream(...)
action = await stream.collect()
results = action.run()
```

**Key Insight:** Streams are lazy IO. Processing is pure, consumption is effectful.

---

### 7. Advanced Caching (Tier 2) - ACCEPTABLE IMPURITY

**Purity Assessment:** EXTERNALLY PURE (internal mutation invisible)

**The Caching Paradox:**
- Caching requires mutable state (cache storage)
- But caching is **externally pure**: same input always produces same output
- Internal mutation is an optimization, not semantic change

**Haskell's Position:** Memoization is referentially transparent if:
1. Results are deterministic
2. Mutation is not observable from outside
3. No semantic change (just performance)

**Design:**

```python
class Cache:
    """
    Referentially transparent cache.

    Internally mutable, but externally pure (if used correctly).
    """

    def __init__(self):
        self._storage: dict[str, Any] = {}  # Mutable!

    def get_or_compute(self, key: str, compute: IO[T]) -> IO[T]:
        """
        Get cached value or compute and cache it.

        This is EXTERNALLY PURE if compute is pure/deterministic.
        """

        def with_cache():
            if key in self._storage:
                # Cache hit - return cached value:
                return self._storage[key]
            else:
                # Cache miss - compute and store:
                value = compute.run()
                self._storage[key] = value
                return value

        return IO(with_cache)

# Usage with pure morphisms:
fetch_data: Morphism[UserId, User, DATABASE]
cache = Cache()

def cached_fetch(user_id: UserId) -> IO[User]:
    key = f"user:{user_id}"
    action = fetch_data.execute(user_id)
    return cache.get_or_compute(key, action)

# This is referentially transparent:
user1 = cached_fetch(123).run()
user2 = cached_fetch(123).run()  # Same result (from cache)

# Same semantics as without cache:
user3 = fetch_data.execute(123).run()
assert user1 == user3  # Observationally equivalent
```

**Tag-Based Invalidation:**

```python
class TaggedCache:
    """Cache with tag-based invalidation (still externally pure)."""

    def __init__(self):
        self._storage: dict[str, tuple[Any, set[str]]] = {}
        self._tag_to_keys: dict[str, set[str]] = {}

    def get_or_compute(
        self,
        key: str,
        compute: IO[T],
        tags: list[str],
    ) -> IO[T]:
        """Get or compute with tags."""

        def with_cache():
            if key in self._storage:
                value, _ = self._storage[key]
                return value
            else:
                value = compute.run()
                self._storage[key] = (value, set(tags))

                # Update tag index:
                for tag in tags:
                    self._tag_to_keys.setdefault(tag, set()).add(key)

                return value

        return IO(with_cache)

    def invalidate(self, tags: list[str]) -> IO[None]:
        """Invalidate all entries with given tags."""

        def do_invalidate():
            for tag in tags:
                if tag in self._tag_to_keys:
                    keys = self._tag_to_keys[tag]
                    for key in keys:
                        if key in self._storage:
                            del self._storage[key]
                    del self._tag_to_keys[tag]

        return IO(do_invalidate)

# Usage:
cache = TaggedCache()

fetch_bills = db.query("SELECT * FROM bills WHERE session_id = $1")

def cached_fetch_bills(session_id: str) -> IO[list[Bill]]:
    key = f"bills:{session_id}"
    tags = ["bills", f"session_{session_id}"]
    action = fetch_bills.execute(session_id)
    return cache.get_or_compute(key, action, tags)

# When session changes:
cache.invalidate(["session_12345"]).run()
```

**Purity Guarantee:** Cache mutations are not observable if:
1. Cached morphisms are deterministic
2. Invalidation happens before observable state changes
3. Cache failures don't affect semantics (just performance)

**When Caching Breaks Purity:**

```python
# BAD: Caching non-deterministic operations
random_value = LLMPrompt(...)  # Non-deterministic!
cached = random_value.with_cache()

# First call:
result1 = cached.execute(input).run()  # "Hello world"

# Second call (from cache):
result2 = cached.execute(input).run()  # "Hello world" (should be different!)

# Cache made a non-deterministic operation appear deterministic!
# This BREAKS referential transparency for non-deterministic functions.
```

**Rule:** Only cache deterministic operations. Mark with types:

```python
class Morphism(Generic[S, T, E]):
    is_deterministic: bool  # New flag

    def with_cache(self) -> "Morphism[S, T, E]":
        if not self.is_deterministic:
            raise ValueError("Cannot cache non-deterministic morphism")
        return CachedMorphism(self, cache)

# Type system enforces:
LLMPrompt.is_deterministic = False  # Can't cache
DatabaseQuery.is_deterministic = True  # Can cache
```

---

### 8. Entity Resolution (Tier 2) - NON-DETERMINISTIC

**Purity Assessment:** IMPURE - LLM calls are non-deterministic

**Violations:**
- LLMs sample from probability distributions
- Same input can produce different outputs
- Temperature > 0 breaks determinism

**Can We Make It Pure?**

**Option 1: Fixed Random Seed (Pseudo-Pure)**
```python
class DeterministicLLM(LLMPrompt):
    """LLM with fixed seed - deterministic (ish)."""

    def __init__(self, ..., seed: int):
        self.seed = seed

    def execute_impl(self, data: S) -> IO[T]:
        def call_llm():
            # Set random seed:
            random.seed(self.seed)

            # Call with temperature=0 for near-determinism:
            response = openai.chat(
                ...,
                temperature=0.0,  # Greedy decoding
                seed=self.seed,   # API-level seed
            )
            return response

        return IO(call_llm)

# This is "nearly pure" - same seed => same output (usually)
# But not truly pure: OpenAI doesn't guarantee determinism
```

**Option 2: Explicitly Model Non-Determinism**

```python
class Random(Effect):
    """Effect for non-deterministic operations."""
    pass

class EntityResolver(Morphism[Query, Match, Effect.RANDOM | Effect.NETWORK]):
    """Entity resolution with explicit non-determinism."""

    effect = Effect.RANDOM | Effect.NETWORK
    is_deterministic = False  # Explicitly non-deterministic

    def execute_impl(self, query: Query) -> IO[Match]:
        """Return IO action for entity resolution."""

        def resolve():
            # LLM call (non-deterministic):
            candidates = fetch_candidates(query.name)

            prompt = f"""
            Which organization matches "{query.name}"?

            Candidates:
            {format_candidates(candidates)}

            Return JSON: {{"match": "...", "confidence": 0.0-1.0}}
            """

            response = llm.call(prompt)
            return parse_match(response)

        return IO(resolve)

# Usage: acknowledge non-determinism
resolver = EntityResolver(...)

# Multiple calls may give different results:
match1 = resolver.execute(query).run()  # 85% confidence
match2 = resolver.execute(query).run()  # 90% confidence (different!)

# This is honest - we don't pretend it's deterministic
```

**Option 3: Ensemble for Stability**

```python
class StableEntityResolver(Morphism[Query, Match, Effect.RANDOM | Effect.NETWORK]):
    """
    Ensemble-based resolution for stability.

    Runs LLM multiple times and takes majority vote.
    Still non-deterministic, but more stable.
    """

    def __init__(self, inner: EntityResolver, n_samples: int = 5):
        self.inner = inner
        self.n_samples = n_samples

    def execute_impl(self, query: Query) -> IO[Match]:
        def resolve_with_ensemble():
            # Run LLM n times:
            matches = []
            for _ in range(self.n_samples):
                action = self.inner.execute(query)
                match = action.run()
                matches.append(match)

            # Take majority vote:
            return majority_vote(matches)

        return IO(resolve_with_ensemble)

# More stable, but still non-deterministic:
stable_resolver = StableEntityResolver(base_resolver, n_samples=5)
```

**Key Insight:** We can't make LLMs pure, but we can:
1. Be honest about non-determinism (type-level tracking)
2. Add stability (ensembling, temperature=0)
3. Provide deterministic fallbacks (rule-based matching)

---

### 9. Change Detection (Tier 2) - STATEFUL

**Purity Assessment:** IMPURE - reads and writes state

**Violations:**
- Compares current data to last-seen state
- Stores state in database
- State access is side effect

**Design:**

```python
class ChangeDetector(EffectfulMorphism[T, Changed[T], Effect.DATABASE]):
    """
    Change detection with explicit state management.

    Type: T --[DATABASE]--> Changed[T]

    Reads last-seen hash from database, compares to current,
    returns change status.
    """

    def __init__(
        self,
        key_fn: Callable[[T], str],
        hash_fn: Callable[[T], str],
        state_store: DatabaseConnection,
    ):
        self.key_fn = key_fn
        self.hash_fn = hash_fn
        self.state_store = state_store

    def execute_impl(self, data: T) -> IO[Changed[T]]:
        """Return IO action for change detection."""

        def detect_change():
            # Compute current state:
            key = self.key_fn(data)
            current_hash = self.hash_fn(data)

            # Read last-seen state (DATABASE effect):
            last_hash = self.state_store.get(f"hash:{key}")

            # Compare:
            if last_hash is None:
                status = ChangeStatus.NEW
            elif last_hash != current_hash:
                status = ChangeStatus.MODIFIED
            else:
                status = ChangeStatus.UNCHANGED

            # Update state (DATABASE effect):
            if status != ChangeStatus.UNCHANGED:
                self.state_store.set(f"hash:{key}", current_hash)

            return Changed(data=data, status=status)

        return IO(detect_change)

# Usage:
detector = ChangeDetector(
    key_fn=lambda ds: ds.session_id,
    hash_fn=lambda ds: ds.dataset_hash,
    state_store=db,
)

# Compose with fetch:
fetch_datasets: Morphism[Query, list[Dataset], NETWORK]
detect_changes = fetch_datasets >> map_morphism(detector)

# detect_changes.effect = NETWORK | DATABASE
# Explicitly stateful at type level

action = detect_changes.execute(query)
changed = action.run()  # Reads and writes state

# Filter to only changed:
changed_only = filter_morphism(lambda c: c.status != ChangeStatus.UNCHANGED)
pipeline = detect_changes >> changed_only
```

**Alternative: Functional State Threading**

For more purity, thread state explicitly:

```python
@dataclass(frozen=True)
class ChangeDetectorState:
    """Immutable state for change detection."""
    hashes: dict[str, str]

    def check_change(self, key: str, current_hash: str) -> tuple[ChangeStatus, "ChangeDetectorState"]:
        """Pure: check change and return new state."""
        if key not in self.hashes:
            status = ChangeStatus.NEW
        elif self.hashes[key] != current_hash:
            status = ChangeStatus.MODIFIED
        else:
            status = ChangeStatus.UNCHANGED

        # Return new state:
        new_hashes = {**self.hashes, key: current_hash}
        return (status, ChangeDetectorState(hashes=new_hashes))

# Pure change detection:
def detect_changes_pure(
    datasets: list[Dataset],
    state: ChangeDetectorState,
) -> tuple[list[Changed[Dataset]], ChangeDetectorState]:
    """Pure function threading state."""
    results = []
    current_state = state

    for ds in datasets:
        key = ds.session_id
        current_hash = hash_dataset(ds)

        status, current_state = current_state.check_change(key, current_hash)
        results.append(Changed(data=ds, status=status))

    return (results, current_state)

# Loading/saving state is effectful:
def load_state() -> IO[ChangeDetectorState]:
    return IO(lambda: ChangeDetectorState(hashes=db.get("change_state")))

def save_state(state: ChangeDetectorState) -> IO[None]:
    return IO(lambda: db.set("change_state", state.hashes))

# Combine:
def detect_changes_pipeline(datasets: list[Dataset]) -> IO[list[Changed[Dataset]]]:
    def run():
        # Load state (DATABASE effect):
        state = load_state().run()

        # Pure computation:
        results, new_state = detect_changes_pure(datasets, state)

        # Save state (DATABASE effect):
        save_state(new_state).run()

        return results

    return IO(run)
```

**Key Insight:** State access is effectful, but state transformations are pure. Separate them for clarity and testability.

---

## Effect System Architecture

### Type-Level Effect Tracking

```python
from typing import TypeVar, Generic
from enum import Flag, auto

class Effect(Flag):
    """
    Effect flags (combinable with |).

    Forms a lattice:
    - PURE is the bottom element (identity)
    - All others are incomparable
    - Combination is union (|)
    """
    PURE = 0
    IO = auto()           # File system
    NETWORK = auto()      # HTTP/API calls
    DATABASE = auto()     # Database access
    RANDOM = auto()       # Non-deterministic
    TIME = auto()         # Time-dependent

    def combine(self, other: "Effect") -> "Effect":
        """Union of effects."""
        return self | other

E = TypeVar("E", bound=Effect)

class Morphism(Generic[S, T, E]):
    """
    Morphism with effect parameter.

    Type signature: S --[E]--> T
    """
    effect: E

    def __init__(self, name: str, dom: DataType, cod: DataType, effect: E):
        self.name = name
        self.dom = dom
        self.cod = cod
        self.effect = effect

    def __rshift__(self, other: "Morphism[T, U, E2]") -> "Morphism[S, U, Effect]":
        """Composition combines effects."""
        combined = self.effect.combine(other.effect)
        return ComposedMorphism(self, other, effect=combined)

    def __matmul__(self, other: "Morphism[S2, T2, E2]") -> "Morphism[S @ S2, T @ T2, Effect]":
        """Parallel composition combines effects."""
        combined = self.effect.combine(other.effect)
        return ParallelMorphism(self, other, effect=combined)

# Type checking example:
def requires_pure(f: Morphism[S, T, Effect.PURE]) -> None:
    """Only accepts pure morphisms."""
    pass

pure_transform = Transform(...)  # Effect.PURE
api_call = APICall(...)          # Effect.NETWORK

requires_pure(pure_transform)  # OK
requires_pure(api_call)          # TYPE ERROR: NETWORK != PURE
```

### Execution Contexts

Separate pure composition from effectful execution:

```python
class ExecutionContext:
    """
    Manages execution of effectful morphisms.

    This is the "main" function boundary - where purity ends.
    """

    def __init__(self):
        self.stats = ExecutionStats()

    def execute(self, morphism: Morphism[S, T, E], data: S) -> T:
        """
        Execute a morphism (possibly effectful).

        This is the impure boundary.
        """
        # Get IO action:
        action = morphism.execute(data)

        # Run action (impure!):
        result = action.run()

        # Track execution:
        self.stats.record(morphism, elapsed_time=...)

        return result

# Usage:
ctx = ExecutionContext()

# Build pipeline (pure):
pipeline = fetch >> transform >> store

# Execute pipeline (impure):
result = ctx.execute(pipeline, input_data)
```

### Testing Pure Code

Pure morphisms are easy to test:

```python
# No mocking needed - it's pure!
def test_transform():
    t = Transform(lambda x: x * 2)
    assert t.execute(5).run() == 10

    # Referential transparency:
    result1 = t.execute(5).run()
    result2 = t.execute(5).run()
    assert result1 == result2

# Effectful morphisms require IO mocking:
def test_database_query():
    # Mock the IO action:
    mock_query = Mock(spec=PostgresQuery)
    mock_query.execute.return_value = IO(lambda: {"id": 123})

    # Test still works:
    action = mock_query.execute(123)
    result = action.run()
    assert result == {"id": 123}

# Pure composition is testable without execution:
def test_pipeline_structure():
    pipeline = f >> g >> h

    # Check effect tracking (no execution):
    assert pipeline.effect == Effect.NETWORK | Effect.DATABASE

    # Check types (no execution):
    assert pipeline.dom == Input
    assert pipeline.cod == Output
```

---

## Implementation Roadmap

### Phase 1: Effect Flags (Simple, Backward Compatible)

Add effect tracking to existing morphisms:

```python
# In morphism.py:
class Morphism:
    effect: Effect = Effect.PURE  # Add this field

    def __rshift__(self, other):
        combined_effect = self.effect.combine(other.effect)
        result = super().__rshift__(other)
        result.effect = combined_effect
        return result

# Update existing morphisms:
Transform.effect = Effect.PURE
APICall.effect = Effect.NETWORK
DatabaseQuery.effect = Effect.DATABASE
LLMPrompt.effect = Effect.NETWORK | Effect.RANDOM
```

**Backward compatible:** Doesn't change APIs, just adds metadata.

### Phase 2: IO Monad (Deferred Execution)

Add IO type for deferred execution:

```python
# In quiver/effects/io.py:
class IO(Generic[T]):
    def __init__(self, action: Callable[[], T]):
        self._action = action

    def run(self) -> T:
        return self._action()

    def map(self, f: Callable[[T], U]) -> "IO[U]":
        return IO(lambda: f(self._action()))

    def flat_map(self, f: Callable[[T], "IO[U]"]) -> "IO[U]":
        return IO(lambda: f(self._action()).run())

# Morphisms return IO:
class Morphism:
    def execute(self, data: S) -> IO[T]:
        return IO(lambda: self.execute_impl(data))
```

**Breaking change:** execute() now returns IO[T] instead of T. Migration needed.

### Phase 3: Type-Level Effects (Advanced)

Full type-level effect tracking:

```python
# Requires Python 3.12+ or typing extensions
class Morphism(Generic[S, T, E]):
    effect: E

    # Type checker can verify:
    def compose(
        self: "Morphism[S, T, E1]",
        other: "Morphism[T, U, E2]"
    ) -> "Morphism[S, U, E1 | E2]":
        ...
```

**Future work:** Depends on Python type system evolution.

---

## Design Principles Summary

### 1. Separate Description from Execution

**Pure:** Building pipelines, composing morphisms
**Impure:** Running `execute()` or `run()`

```python
# Pure:
pipeline = fetch >> transform >> store

# Impure:
result = pipeline.execute(data).run()
```

### 2. Effects in Types, Not Just Runtime

**Track effects explicitly:**
```python
f: Morphism[A, B, PURE]
g: Morphism[B, C, NETWORK]
h = f >> g  # h: Morphism[A, C, NETWORK]
```

### 3. Acceptable Impurity

Some impurities don't break referential transparency:
- **Caching:** Internal mutation, external purity
- **Lazy evaluation:** Defers computation, same result
- **Logging:** Doesn't affect output

### 4. Honest About Non-Determinism

Don't pretend non-deterministic operations are pure:
```python
LLMPrompt.effect = Effect.RANDOM  # Explicit!
LLMPrompt.is_deterministic = False
```

### 5. Composition Preserves Guarantees

```python
pure >> pure == pure
pure >> effectful == effectful
deterministic >> non_deterministic == non_deterministic
```

---

## Conclusion: Threadbare with Purity

We can implement ALL Threadbare features while maintaining purity:

1. **Neo4j Connector** - Effectful (DATABASE), deferred execution
2. **Conditional Morphisms** - Pure or effectful (inherits from branches)
3. **Batch Processing** - Effectful (TIME), explicit delays
4. **Vector Stores** - Effectful (DATABASE), cached with tags
5. **PDF Loading** - Effectful (IO), or pure if using bytes
6. **Streaming** - Lazy IO, pure processing, effectful consumption
7. **Advanced Caching** - Externally pure (acceptable internal mutation)
8. **Entity Resolution** - Explicitly non-deterministic (RANDOM effect)
9. **Change Detection** - Effectful (DATABASE), thread state explicitly

**Key Architectural Decisions:**

1. **Effect flags:** Add Effect enum to all morphisms
2. **IO monad:** Return IO[T] from execute, defer execution to run()
3. **Pure composition:** All pipeline building is pure
4. **Impure boundary:** ExecutionContext.execute() is where effects run
5. **Type-level tracking:** Effects propagate through composition

**What We Preserve:**

- Referential transparency for pure morphisms
- Composability - pure and effectful morphisms compose uniformly
- Testability - pure code needs no mocks
- Categorical laws - hold for pure morphisms, documented for effectful

**What We Gain:**

- Explicit effect tracking at type level
- Clear boundaries between pure and effectful code
- Ability to reason about effects locally
- Safe optimization of pure code
- Honest representation of non-determinism

**The Bottom Line:** Purity is not about eliminating effects—it's about **isolating, tracking, and deferring them**. Quiver can handle real-world effectful workflows while maintaining the mathematical rigor that makes it reliable, composable, and verifiable.

Category theory meets activism, with purity intact.
