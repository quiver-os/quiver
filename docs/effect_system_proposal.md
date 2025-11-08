# Quiver Effect System: Proposal for Threadbare Integration

**Authors:** FP Purist Agent + Category Theory Rigorist Agent
**Date:** 2025-11-06
**Status:** Proposal for Discussion

---

## Problem Statement

Threadbare requires inherently effectful operations (Neo4j writes, LLM calls, file I/O, rate limiting) that appear to conflict with Quiver's verified purity guarantees.

**Question:** How do we support real-world effects while preserving:
1. Referential transparency
2. Categorical laws (identity, associativity)
3. Type-safe composition
4. Testability without mocks

---

## Proposed Solution: Stratified Effect System

### Layer 1: Effect Classification (Runtime Metadata)

Add effect tracking as metadata (backward compatible):

```python
from enum import Flag, auto

class Effect(Flag):
    """Effect kinds form a join-semilattice."""
    PURE = 0
    IO = auto()           # File system
    NETWORK = auto()      # HTTP/API
    DATABASE = auto()     # Database access
    RANDOM = auto()       # Non-deterministic
    TIME = auto()         # Time-dependent

class Morphism:
    effect: Effect = Effect.PURE

    def __rshift__(self, other: "Morphism") -> "Morphism":
        """Composition propagates effects."""
        result = super().__rshift__(other)
        result.effect = self.effect | other.effect  # Union
        return result
```

**Properties:**
- Backward compatible (doesn't change APIs)
- Runtime checking of effect propagation
- Effects form a lattice: `pure | effectful = effectful`

### Layer 2: Deferred Execution (IO Monad)

Separate **description** of effects from **execution**:

```python
from typing import Callable, Generic, TypeVar

T = TypeVar("T")
U = TypeVar("U")

class IO(Generic[T]):
    """
    Deferred effectful computation.

    An IO[T] is a DESCRIPTION of how to produce T with effects.
    Building IO values is pure. Only run() executes effects.
    """

    def __init__(self, action: Callable[[], T]):
        """Create IO action (pure - just stores the function)."""
        self._action = action

    def run(self) -> T:
        """Execute the effect (impure boundary)."""
        return self._action()

    # Functor instance:
    def map(self, f: Callable[[T], U]) -> "IO[U]":
        """Map over result (pure)."""
        return IO(lambda: f(self._action()))

    # Monad instance:
    def flat_map(self, f: Callable[[T], "IO[U]"]) -> "IO[U]":
        """Sequence effects (pure)."""
        return IO(lambda: f(self._action()).run())

    # Syntactic sugar:
    def __rshift__(self, other: "IO[U]") -> "IO[U]":
        """Sequence: self >> other."""
        return self.flat_map(lambda _: other)
```

**Categorical Properties:**

IO forms a monad:
```python
# Identity laws:
IO.pure(x).flat_map(f) == f(x)
io.flat_map(IO.pure) == io

# Associativity:
io.flat_map(f).flat_map(g) == io.flat_map(lambda x: f(x).flat_map(g))
```

**Key Insight:** Composing IO actions is PURE. Only `run()` is impure.

### Layer 3: Morphisms Return IO Actions

Effectful morphisms return IO actions, not results:

```python
class EffectfulMorphism(Morphism[S, T]):
    """Base class for morphisms with effects."""

    def execute_impl(self, data: S) -> IO[T]:
        """
        Return IO action describing the effect.

        This method is PURE - it just builds a description.
        """
        pass

# Example: Database query
class PostgresQuery(EffectfulMorphism[UserId, User]):
    effect = Effect.DATABASE

    def execute_impl(self, user_id: UserId) -> IO[User]:
        """Pure - returns IO action."""
        return IO(lambda: self._do_query(user_id))

    def _do_query(self, user_id: UserId) -> User:
        """Impure - actual database access."""
        conn = psycopg2.connect(self.connection_string)
        cursor = conn.cursor()
        cursor.execute(self.query, {"user_id": user_id})
        return cursor.fetchone()

# Usage:
query = PostgresQuery(...)

# Pure - builds description:
action: IO[User] = query.execute(123)

# Impure - executes:
user: User = action.run()
```

**Composition remains pure:**

```python
fetch: Morphism[UserId, User]     # Returns IO[User]
transform: Morphism[User, DTO]     # Returns IO[DTO]
store: Morphism[DTO, None]         # Returns IO[None]

# Compose (pure):
pipeline = fetch >> transform >> store

# Execute (impure):
action = pipeline.execute(user_id)  # Returns IO[None]
action.run()  # Actually runs the pipeline
```

---

## Migration Path

### Phase 1: Add Effect Metadata (Immediate)

```python
# Update existing morphisms:
Transform.effect = Effect.PURE
APICall.effect = Effect.NETWORK
DatabaseQuery.effect = Effect.DATABASE
LLMPrompt.effect = Effect.NETWORK | Effect.RANDOM

# Add effect propagation to composition:
class Morphism:
    def __rshift__(self, other):
        result = super().__rshift__(other)
        result.effect = self.effect | other.effect
        return result
```

**Status:** Backward compatible, can be added immediately.

### Phase 2: IO Monad (Breaking Change)

```python
# Change execute signature:
class Morphism:
    def execute(self, data: S) -> IO[T]:  # Was: -> T
        return IO(lambda: self.execute_impl(data))

# Update all callsites:
# Old:
result = morphism.execute(data)

# New:
result = morphism.execute(data).run()

# Or in pipelines:
action = pipeline.execute(data)
result = action.run()
```

**Status:** Breaking change, requires migration.

**Migration Strategy:**
1. Add `execute_io()` method that returns IO[T]
2. Keep `execute()` for backward compatibility (calls `execute_io().run()`)
3. Deprecate `execute()` over one release cycle
4. Remove `execute()` in next major version

### Phase 3: Type-Level Effects (Future)

Full type-level effect tracking with generics:

```python
E = TypeVar("E", bound=Effect)

class Morphism(Generic[S, T, E]):
    effect: E

    def __rshift__(
        self: "Morphism[S, T, E1]",
        other: "Morphism[T, U, E2]"
    ) -> "Morphism[S, U, E1 | E2]":
        ...
```

**Status:** Future work, depends on Python type system capabilities.

---

## Threadbare Feature Implementation

### 1. Neo4j Connector

```python
class Neo4jQuery(EffectfulMorphism[Input, Output]):
    effect = Effect.DATABASE

    def execute_impl(self, data: Input) -> IO[Output]:
        return IO(lambda: self._run_cypher(data))

# Composition is pure:
pipeline = fetch_from_postgres >> transform >> neo4j_create

# Execution is impure:
pipeline.execute(data).run()
```

### 2. Conditional Morphisms

```python
class Branch(Morphism[S, T]):
    def __init__(self, condition, branches):
        # Effect is union of all branches:
        self.effect = Effect.PURE
        for branch in branches.values():
            self.effect = self.effect | branch.effect

    def execute_impl(self, data: S) -> IO[T]:
        branch_key = self.condition(data)  # Pure selection
        return self.branches[branch_key].execute(data)

# Type-safe:
Branch({
    "high_confidence": identity_morphism,  # PURE
    "low_confidence": llm_classify,        # NETWORK | RANDOM
})
# => effect = NETWORK | RANDOM
```

### 3. Batch Processing

```python
class Batch(EffectfulMorphism[list[S], list[T]]):
    def __init__(self, inner, batch_size, delay_ms):
        # Effect is TIME (delays) plus inner's effect:
        self.effect = Effect.TIME | inner.effect

    def execute_impl(self, items: list[S]) -> IO[list[T]]:
        def run_batches():
            results = []
            for batch in chunks(items, self.batch_size):
                for item in batch:
                    result = self.inner.execute(item).run()
                    results.append(result)
                time.sleep(self.delay_ms / 1000)  # TIME effect
            return results

        return IO(run_batches)
```

### 4. Vector Stores

```python
class VectorStoreWrite(EffectfulMorphism):
    effect = Effect.DATABASE

    def execute_impl(self, data: tuple[str, list[float]]) -> IO[str]:
        return IO(lambda: self._store_embedding(data))

# Compose with embeddings:
embed_and_store = embed >> vector_store.write()
# Effect: NETWORK | DATABASE
```

### 5. PDF Loading

```python
class PDFLoader(EffectfulMorphism[Path, Text]):
    effect = Effect.IO

    def execute_impl(self, path: Path) -> IO[Text]:
        return IO(lambda: self._load_pdf(path))

# Or more pure: work with bytes
class PDFParser(Morphism[bytes, Text]):
    effect = Effect.PURE  # Parsing is pure!

    def execute_impl(self, pdf_bytes: bytes) -> IO[Text]:
        return IO(lambda: extract_text(pdf_bytes))

# Avoid filesystem:
fetch_bytes >> parse_pdf >> classify
# Effect: NETWORK only (no IO!)
```

### 6. Streaming

```python
class Stream(Generic[T]):
    """Lazy stream with deferred effects."""

    def __init__(self, source: Callable[[], Iterator[IO[T]]], effect: Effect):
        self._source = source
        self.effect = effect

    def map(self, f: Callable[[T], U]) -> "Stream[U]":
        """Pure transformation."""
        def mapped():
            for action in self._source():
                yield action.map(f)
        return Stream(mapped, self.effect)

    def collect(self) -> IO[list[T]]:
        """Consume stream (returns IO action)."""
        def run():
            return [action.run() for action in self._source()]
        return IO(run)

# Usage:
stream = (
    fetch_bills_stream()     # Effect: DATABASE
    .filter(lambda b: ...)    # Pure
    .map(classify)            # Effect: NETWORK
)
# stream.effect = DATABASE | NETWORK

# Collect (pure - returns IO):
action = stream.collect()

# Execute (impure):
results = action.run()
```

### 7. Advanced Caching

```python
class CachedMorphism(Morphism[S, T]):
    """
    Cached morphism (externally pure).

    Internal mutation is not observable if inner is deterministic.
    """

    def __init__(self, inner: Morphism[S, T], cache: Cache):
        self.inner = inner
        self.cache = cache
        self.effect = inner.effect  # Same effect

    def execute_impl(self, data: S) -> IO[T]:
        def with_cache():
            key = self.cache_key(data)

            if key in self.cache:
                return self.cache[key]  # Cache hit

            # Cache miss:
            action = self.inner.execute(data)
            result = action.run()
            self.cache[key] = result
            return result

        return IO(with_cache)

# Externally pure if inner is deterministic:
cached = CachedMorphism(deterministic_query, cache)

# Observationally equivalent:
result1 = cached.execute(input).run()
result2 = cached.execute(input).run()
assert result1 == result2  # Same result (from cache)
```

**Rule:** Only cache deterministic morphisms:

```python
class Morphism:
    is_deterministic: bool = True

    def with_cache(self, cache):
        if not self.is_deterministic:
            raise ValueError("Cannot cache non-deterministic morphism")
        return CachedMorphism(self, cache)

# Type checking:
LLMPrompt.is_deterministic = False  # Can't cache
DatabaseQuery.is_deterministic = True  # Can cache
```

### 8. Entity Resolution (Non-Deterministic)

```python
class EntityResolver(EffectfulMorphism[Query, Match]):
    effect = Effect.NETWORK | Effect.RANDOM
    is_deterministic = False  # Explicit!

    def execute_impl(self, query: Query) -> IO[Match]:
        """Returns IO action for resolution."""
        return IO(lambda: self._resolve_with_llm(query))

# Be honest about non-determinism:
resolver = EntityResolver(...)

# Different calls may give different results:
match1 = resolver.execute(query).run()
match2 = resolver.execute(query).run()  # May differ!
```

### 9. Change Detection

```python
class ChangeDetector(EffectfulMorphism[T, Changed[T]]):
    effect = Effect.DATABASE  # Reads/writes state

    def execute_impl(self, data: T) -> IO[Changed[T]]:
        def detect():
            key = self.key_fn(data)
            current_hash = self.hash_fn(data)

            # Read state (DATABASE effect):
            last_hash = self.state_store.get(f"hash:{key}")

            # Compare:
            if last_hash != current_hash:
                status = ChangeStatus.MODIFIED
                # Write state (DATABASE effect):
                self.state_store.set(f"hash:{key}", current_hash)
            else:
                status = ChangeStatus.UNCHANGED

            return Changed(data=data, status=status)

        return IO(detect)

# Alternative: Thread state explicitly (more pure):
def detect_changes_pure(
    datasets: list[Dataset],
    state: DetectorState,
) -> tuple[list[Changed[Dataset]], DetectorState]:
    """Pure function - no effects."""
    results = []
    current_state = state

    for ds in datasets:
        status, current_state = current_state.check_change(
            key=ds.id,
            hash=hash_dataset(ds)
        )
        results.append(Changed(data=ds, status=status))

    return (results, current_state)

# Load/save state is effectful:
def with_persistence(datasets: list[Dataset]) -> IO[list[Changed[Dataset]]]:
    def run():
        state = load_state().run()  # DATABASE effect
        results, new_state = detect_changes_pure(datasets, state)  # Pure!
        save_state(new_state).run()  # DATABASE effect
        return results
    return IO(run)
```

---

## Categorical Laws with Effects

### Pure Morphisms

Pure morphisms satisfy all categorical laws strictly:

```python
# Identity:
f >> id == id >> f == f

# Associativity:
(f >> g) >> h == f >> (g >> h)

# For IO monad:
IO.pure(x).flat_map(f) == f(x)
io.flat_map(IO.pure) == io
```

### Effectful Morphisms

Effectful morphisms satisfy laws **up to IO equivalence**:

```python
# Identity (up to IO equivalence):
f >> id ≅ id >> f ≅ f
# Where ≅ means "produce observationally equivalent IO actions"

# Associativity (up to IO equivalence):
(f >> g) >> h ≅ f >> (g >> h)

# Formally:
forall x. ((f >> g) >> h).execute(x).run() == (f >> (g >> h)).execute(x).run()
```

**Key Insight:** Laws hold for IO action construction (pure), not for execution (impure).

### Effect Propagation Laws

```python
# Effect lattice:
PURE | PURE = PURE
PURE | E = E
E1 | E2 = E1 ∪ E2

# Composition:
(f: S → T [E1]) >> (g: T → U [E2]) = (f >> g): S → U [E1 | E2]

# Parallel:
(f: S → T [E1]) @ (g: S' → T' [E2]) = (f @ g): (S ⊗ S') → (T ⊗ T') [E1 | E2]
```

---

## Testing with Effects

### Pure Code (No Mocks Needed)

```python
def test_pure_transform():
    t = Transform(lambda x: x * 2)

    # Build action (pure):
    action = t.execute(5)

    # Execute (impure):
    assert action.run() == 10

    # Referential transparency:
    assert action.run() == action.run()

def test_pure_composition():
    f = Transform(lambda x: x + 1)
    g = Transform(lambda x: x * 2)
    h = f >> g

    # Test without executing:
    assert h.effect == Effect.PURE
    assert h.dom == f.dom
    assert h.cod == g.cod

    # Test execution:
    assert h.execute(5).run() == 12
```

### Effectful Code (Mock IO)

```python
def test_database_query():
    # Mock the IO action:
    mock_query = Mock(spec=PostgresQuery)
    mock_query.execute.return_value = IO(lambda: {"id": 123})

    # Test returns correct IO:
    action = mock_query.execute(123)
    assert isinstance(action, IO)

    # Test execution:
    result = action.run()
    assert result == {"id": 123}

def test_pipeline_with_effects():
    # Mock effectful morphisms:
    fetch = Mock(effect=Effect.DATABASE)
    fetch.execute.return_value = IO(lambda: User(id=1))

    store = Mock(effect=Effect.DATABASE)
    store.execute.return_value = IO(lambda: None)

    # Pure transform:
    transform = Transform(lambda u: UserDTO(u.id, u.name))

    # Compose:
    pipeline = fetch >> transform >> store

    # Test effect propagation:
    assert pipeline.effect == Effect.DATABASE

    # Test execution:
    action = pipeline.execute(1)
    action.run()  # Executes mocks
```

### Property-Based Testing

```python
from hypothesis import given
import hypothesis.strategies as st

@given(st.integers())
def test_transform_pure(x):
    """Property: Transform is deterministic."""
    t = Transform(lambda x: x * 2)
    action = t.execute(x)

    # Same result every time:
    result1 = action.run()
    result2 = action.run()
    assert result1 == result2

@given(st.integers())
def test_composition_associative(x):
    """Property: Composition is associative."""
    f = Transform(lambda x: x + 1)
    g = Transform(lambda x: x * 2)
    h = Transform(lambda x: x - 3)

    lhs = ((f >> g) >> h).execute(x).run()
    rhs = (f >> (g >> h)).execute(x).run()

    assert lhs == rhs
```

---

## Open Questions for Discussion

### 1. Effect Granularity

How fine-grained should effects be?

**Option A: Coarse (Current Proposal)**
```python
class Effect(Flag):
    PURE = 0
    IO = auto()
    NETWORK = auto()
    DATABASE = auto()
    RANDOM = auto()
    TIME = auto()
```

**Option B: Fine-Grained**
```python
class Effect(Flag):
    PURE = 0
    FILE_READ = auto()
    FILE_WRITE = auto()
    HTTP_GET = auto()
    HTTP_POST = auto()
    DB_READ = auto()
    DB_WRITE = auto()
    DB_TRANSACTION = auto()
    # ...
```

**Trade-off:** Coarse is simpler, fine-grained is more precise.

### 2. Effect Inference

Should effects be inferred or explicit?

**Explicit (Proposed):**
```python
class Neo4jQuery(EffectfulMorphism):
    effect = Effect.DATABASE  # Explicit
```

**Inferred (Alternative):**
```python
class Neo4jQuery(EffectfulMorphism):
    # Effect inferred from execute_impl body
    def execute_impl(self, data):
        return IO(lambda: db.query(...))  # IO usage => not PURE
```

**Trade-off:** Explicit is clearer, inferred is more automated.

### 3. Backward Compatibility

How do we handle the breaking change from `execute() -> T` to `execute() -> IO[T]`?

**Proposed Migration:**
1. Add `execute_io() -> IO[T]` (new method)
2. Keep `execute() -> T` (calls `execute_io().run()`)
3. Deprecate `execute()` in v0.2.0
4. Remove `execute()` in v0.3.0

**Alternative:** Big bang migration in v0.2.0 with migration guide.

### 4. Performance Overhead

Does IO monad add overhead?

**Benchmark needed:**
```python
# Before:
result = morphism.execute(data)

# After:
result = morphism.execute(data).run()
```

Additional function call and lambda allocation. Likely negligible, but should measure.

### 5. Effect Composition Semantics

Should effects compose as union (current) or something more sophisticated?

**Union (Current):**
```python
IO | NETWORK = IO | NETWORK  # Both present
```

**Alternative: Effect Subsumption**
```python
# Could DB_TRANSACTION subsume DB_READ and DB_WRITE?
DB_TRANSACTION | DB_READ = DB_TRANSACTION
```

**Trade-off:** Union is simpler, subsumption is more precise.

---

## Recommendation

**Immediate (v0.2.0):**
1. Add Effect metadata to all morphisms (Phase 1)
2. Implement IO monad (Phase 2)
3. Add `execute_io()` method, keep `execute()` for compatibility
4. Update Threadbare features to use IO monad

**Short-term (v0.2.x):**
1. Deprecate `execute()` in favor of `execute_io().run()`
2. Add comprehensive tests for effect propagation
3. Document effect system in user guide

**Long-term (v0.3.0+):**
1. Remove deprecated `execute()`
2. Explore type-level effect tracking (Phase 3)
3. Consider algebraic effects library (e.g., effect handlers)

---

## Summary

This proposal provides a **pragmatic effect system** that:

1. **Preserves purity** - Pure code is truly pure, effects are isolated
2. **Tracks effects** - Type system knows what's pure and what's not
3. **Defers execution** - IO monad separates description from execution
4. **Composes uniformly** - Pure and effectful morphisms compose the same way
5. **Maintains laws** - Categorical laws hold up to IO equivalence
6. **Enables Threadbare** - All required features can be implemented

The system is **grounded in established FP practice** (Haskell IO, Scala ZIO) while remaining **pragmatic for Python**.

**Next Steps:**
1. Review with category-theory-rigorist agent
2. Prototype implementation
3. Benchmark performance
4. Update Threadbare roadmap

---

**For Discussion:** How does this align with your categorical rigor requirements?
