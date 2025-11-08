# IO Monad Implementation Guide for Quiver

**Purpose:** Concrete implementation guide for adding IO monad to Quiver while preserving backward compatibility.

**Target:** v0.2.0 release

---

## Implementation Plan

### Step 1: Add IO Type (New Module)

Create `/home/jane/Work/quiver/src/quiver/effects/io.py`:

```python
"""
IO Monad for deferred execution of effects.

An IO[T] represents a description of how to compute a T with side effects.
Building IO values is pure. Only run() executes effects.
"""

from typing import Callable, Generic, TypeVar, Union

T = TypeVar("T")
U = TypeVar("U")


class IO(Generic[T]):
    """
    Deferred effectful computation.

    An IO[T] is a value that describes how to produce a T with side effects.
    It's referentially transparent - building IO values is pure.
    Only run() actually performs effects.

    Examples:
        >>> # Create IO action (pure):
        >>> action = IO(lambda: print("Hello"))
        >>> action  # Nothing printed yet!

        >>> # Execute action (impure):
        >>> action.run()  # NOW it prints "Hello"

        >>> # Composition is pure:
        >>> action1 = IO(lambda: read_file("input.txt"))
        >>> action2 = action1.map(lambda text: text.upper())
        >>> action3 = action2.flat_map(lambda text: IO(lambda: write_file("output.txt", text)))
        >>> # Nothing executed yet!

        >>> # Execute composed action:
        >>> action3.run()  # NOW files are read/written
    """

    def __init__(self, action: Callable[[], T]):
        """
        Create an IO action.

        Args:
            action: Thunk that performs the effect when called.

        Note: This is PURE - it just stores the function.
        """
        self._action = action

    def run(self) -> T:
        """
        Execute the IO action.

        This is the IMPURE boundary where effects happen.

        Returns:
            Result of executing the action.
        """
        return self._action()

    # Functor instance:
    def map(self, f: Callable[[T], U]) -> "IO[U]":
        """
        Map a function over the result (functor).

        This is PURE - it builds a new IO action without executing.

        Args:
            f: Function to apply to the result

        Returns:
            New IO action that will apply f to the result

        Examples:
            >>> action = IO(lambda: 5)
            >>> doubled = action.map(lambda x: x * 2)
            >>> doubled.run()  # 10
        """
        return IO(lambda: f(self._action()))

    # Applicative instance:
    def ap(self, f_io: "IO[Callable[[T], U]]") -> "IO[U]":
        """
        Apply a function in IO to a value in IO (applicative).

        This is PURE.

        Args:
            f_io: IO containing a function

        Returns:
            IO applying the function to this value

        Examples:
            >>> value = IO(lambda: 5)
            >>> func = IO(lambda: lambda x: x * 2)
            >>> result = value.ap(func)
            >>> result.run()  # 10
        """
        return IO(lambda: f_io.run()(self.run()))

    # Monad instance:
    def flat_map(self, f: Callable[[T], "IO[U]"]) -> "IO[U]":
        """
        Sequence dependent effects (monad bind).

        This is PURE - it builds a description of sequencing.

        Args:
            f: Function that takes a value and returns an IO action

        Returns:
            IO action that sequences self and f

        Examples:
            >>> read = IO(lambda: open("file.txt").read())
            >>> write = lambda text: IO(lambda: open("out.txt", "w").write(text))
            >>> pipeline = read.flat_map(write)
            >>> pipeline.run()  # Reads then writes
        """
        return IO(lambda: f(self._action()).run())

    # Syntactic sugar:
    def __rshift__(self, other: "IO[U]") -> "IO[U]":
        """
        Sequence two IO actions, discarding first result.

        Syntactic sugar: self >> other

        Args:
            other: IO action to run after this one

        Returns:
            IO action that runs self then other

        Examples:
            >>> print_hello = IO(lambda: print("Hello"))
            >>> print_world = IO(lambda: print("World"))
            >>> both = print_hello >> print_world
            >>> both.run()  # Prints "Hello\nWorld"
        """
        return self.flat_map(lambda _: other)

    def __repr__(self) -> str:
        """Readable representation."""
        return f"IO(<action>)"


# Convenience constructors:

def pure(value: T) -> IO[T]:
    """
    Lift a pure value into IO (return/pure for the monad).

    Args:
        value: Pure value to lift

    Returns:
        IO action that returns the value

    Examples:
        >>> action = pure(42)
        >>> action.run()  # 42
    """
    return IO(lambda: value)


def sequence(actions: list[IO[T]]) -> IO[list[T]]:
    """
    Sequence a list of IO actions.

    Args:
        actions: List of IO actions

    Returns:
        IO action that runs all actions and collects results

    Examples:
        >>> actions = [IO(lambda: i) for i in range(5)]
        >>> all_results = sequence(actions)
        >>> all_results.run()  # [0, 1, 2, 3, 4]
    """
    def run_all():
        return [action.run() for action in actions]

    return IO(run_all)


def traverse(f: Callable[[T], IO[U]], values: list[T]) -> IO[list[U]]:
    """
    Map each value through an effectful function and sequence results.

    Args:
        f: Function from T to IO[U]
        values: List of values

    Returns:
        IO action that applies f to each value and collects results

    Examples:
        >>> def read_line(n: int) -> IO[str]:
        ...     return IO(lambda: input(f"Line {n}: "))
        >>> lines = traverse(read_line, [1, 2, 3])
        >>> lines.run()  # Prompts for 3 lines
    """
    return sequence([f(v) for v in values])


# Monad laws (for documentation/testing):

def test_monad_laws():
    """
    Verify IO satisfies monad laws.

    Left identity:  pure(x).flat_map(f) == f(x)
    Right identity: io.flat_map(pure) == io
    Associativity:  io.flat_map(f).flat_map(g) == io.flat_map(lambda x: f(x).flat_map(g))
    """
    # Left identity:
    x = 5
    f = lambda n: IO(lambda: n * 2)
    assert pure(x).flat_map(f).run() == f(x).run()

    # Right identity:
    io = IO(lambda: 42)
    assert io.flat_map(pure).run() == io.run()

    # Associativity:
    g = lambda n: IO(lambda: n + 1)
    lhs = io.flat_map(f).flat_map(g).run()
    rhs = io.flat_map(lambda x: f(x).flat_map(g)).run()
    assert lhs == rhs
```

### Step 2: Add Effect Enum (New Module)

Create `/home/jane/Work/quiver/src/quiver/effects/effect.py`:

```python
"""
Effect tracking for morphisms.

Effects form a join-semilattice where PURE is the bottom element
and combination is union (|).
"""

from enum import Flag, auto


class Effect(Flag):
    """
    Effect kinds in Quiver.

    Effects are combinable with | operator to form unions.
    Forms a join-semilattice:
    - PURE is the bottom (identity element)
    - | is the join operation (union)

    Examples:
        >>> Effect.PURE | Effect.IO
        Effect.IO

        >>> Effect.IO | Effect.NETWORK
        Effect.IO | Effect.NETWORK

        >>> Effect.DATABASE | Effect.DATABASE
        Effect.DATABASE
    """

    PURE = 0                    # No side effects
    IO = auto()                 # File system I/O
    NETWORK = auto()            # HTTP/API calls
    DATABASE = auto()           # Database access
    RANDOM = auto()             # Non-deterministic operations
    TIME = auto()               # Time-dependent operations

    def is_pure(self) -> bool:
        """Check if effect is pure."""
        return self == Effect.PURE

    def is_effectful(self) -> bool:
        """Check if effect is effectful."""
        return self != Effect.PURE

    def __str__(self) -> str:
        """Readable string representation."""
        if self == Effect.PURE:
            return "Pure"

        # Multiple effects:
        effects = []
        if Effect.IO in self:
            effects.append("IO")
        if Effect.NETWORK in self:
            effects.append("Network")
        if Effect.DATABASE in self:
            effects.append("Database")
        if Effect.RANDOM in self:
            effects.append("Random")
        if Effect.TIME in self:
            effects.append("Time")

        return " | ".join(effects) if effects else "Unknown"


# Effect lattice operations:

def combine_effects(*effects: Effect) -> Effect:
    """
    Combine multiple effects (join in lattice).

    Args:
        effects: Effects to combine

    Returns:
        Union of all effects

    Examples:
        >>> combine_effects(Effect.IO, Effect.NETWORK, Effect.PURE)
        Effect.IO | Effect.NETWORK
    """
    result = Effect.PURE
    for effect in effects:
        result = result | effect
    return result


def subsumes(e1: Effect, e2: Effect) -> bool:
    """
    Check if e1 subsumes e2 (e2 is a subset of e1).

    Args:
        e1: First effect
        e2: Second effect

    Returns:
        True if e2 is a subset of e1

    Examples:
        >>> subsumes(Effect.IO | Effect.NETWORK, Effect.IO)
        True

        >>> subsumes(Effect.IO, Effect.NETWORK)
        False
    """
    return (e1 & e2) == e2
```

### Step 3: Update Morphism Base Class

Update `/home/jane/Work/quiver/src/quiver/core/morphism.py`:

```python
# Add imports:
from quiver.effects.io import IO, pure
from quiver.effects.effect import Effect

class Morphism(monoidal.Box, ABC, Generic[S, T]):
    """
    Abstract base class for all morphisms in Quiver.

    Now with effect tracking and IO monad support!
    """

    # Effect tracking (NEW):
    effect: Effect = Effect.PURE  # Override in subclasses

    # Existing fields:
    is_pure: bool = True  # DEPRECATED - use effect instead
    default_cost: float = 0.0
    default_latency: float = 0.0

    # ... existing __init__ ...

    @abstractmethod
    def execute_impl(self, data: S) -> T:
        """
        Execute the morphism on data.

        This is the legacy interface. Subclasses should prefer
        implementing execute_io_impl() instead.
        """
        pass

    def execute_io_impl(self, data: S) -> IO[T]:
        """
        Execute the morphism, returning an IO action.

        Override this method in new code. Default implementation
        wraps execute_impl() in IO for backward compatibility.

        Args:
            data: Input data

        Returns:
            IO action that produces the output
        """
        return IO(lambda: self.execute_impl(data))

    def execute(self, data: S) -> T:
        """
        Execute the morphism with statistics tracking.

        DEPRECATED: Use execute_io() instead. This method will be
        removed in v0.3.0.

        Args:
            data: Input data

        Returns:
            Transformed data
        """
        self._execution_count += 1
        return self.execute_impl(data)

    def execute_io(self, data: S) -> IO[T]:
        """
        Execute the morphism, returning an IO action.

        This is the new preferred way to execute morphisms.

        Args:
            data: Input data

        Returns:
            IO action that produces the output

        Examples:
            >>> morphism = Transform(lambda x: x * 2)
            >>> action = morphism.execute_io(5)  # Pure - returns IO
            >>> result = action.run()            # Impure - executes
            >>> assert result == 10
        """
        self._execution_count += 1
        return self.execute_io_impl(data)

    def __rshift__(self, other: "Morphism") -> "Morphism":
        """
        Sequential composition with effect tracking.

        Effect of composition is union of component effects.
        """
        result = super().__rshift__(other)

        # Propagate effects:
        result.effect = self.effect | other.effect

        # Update is_pure (backward compatibility):
        result.is_pure = result.effect.is_pure()

        return result

    def __matmul__(self, other: "Morphism") -> "Morphism":
        """
        Parallel composition with effect tracking.

        Effect of parallel composition is union of component effects.
        """
        result = super().__matmul__(other)

        # Propagate effects:
        result.effect = self.effect | other.effect
        result.is_pure = result.effect.is_pure()

        return result
```

### Step 4: Update Morphism Types

Update `/home/jane/Work/quiver/src/quiver/morphisms/types.py`:

```python
from quiver.effects.io import IO
from quiver.effects.effect import Effect

# Update pure morphisms:
class Transform(Morphism):
    effect = Effect.PURE  # NEW

    # Keep existing implementation, but add IO version:
    def execute_io_impl(self, data: Any) -> IO[Any]:
        """Transform is pure - wrap in IO."""
        return IO(lambda: self.execute_impl(data))

class Filter(Morphism):
    effect = Effect.PURE

    def execute_io_impl(self, data: Any) -> IO[Any]:
        return IO(lambda: self.execute_impl(data))

# Update effectful morphisms:
class APICall(Morphism):
    effect = Effect.NETWORK  # NEW
    is_pure = False  # Keep for backward compatibility

    def execute_io_impl(self, data: Any) -> IO[Any]:
        """API call returns IO action."""
        return IO(lambda: self.execute_impl(data))

class DatabaseQuery(Morphism):
    effect = Effect.DATABASE
    is_pure = False

    def execute_io_impl(self, data: Any) -> IO[Any]:
        return IO(lambda: self.execute_impl(data))

class LLMPrompt(Morphism):
    effect = Effect.NETWORK | Effect.RANDOM  # Multiple effects!
    is_pure = False

    def execute_io_impl(self, data: Any) -> IO[Any]:
        return IO(lambda: self.execute_impl(data))
```

### Step 5: Add Threadbare Features

#### Neo4j Connector

Create `/home/jane/Work/quiver/src/quiver/connectors/neo4j.py`:

```python
"""
Neo4j graph database connector.
"""

from typing import Any, Optional

try:
    from neo4j import GraphDatabase
except ImportError:
    GraphDatabase = None

from quiver.core.types import DataType
from quiver.morphisms import DatabaseQuery
from quiver.effects.io import IO
from quiver.effects.effect import Effect


class Neo4jError(Exception):
    """Exception raised when Neo4j operations fail."""
    pass


class Neo4jQuery(DatabaseQuery):
    """
    Neo4j Cypher query morphism.

    Type: Input --[DATABASE]--> Output

    Examples:
        >>> query = Neo4jQuery(
        ...     name="create_org",
        ...     uri="bolt://localhost:7687",
        ...     auth=("neo4j", "password"),
        ...     cypher="CREATE (o:Organization {name: $name}) RETURN o",
        ...     dom=OrgName,
        ...     cod=GraphNode
        ... )
        >>> action = query.execute_io({"name": "ACLU"})
        >>> node = action.run()
    """

    effect = Effect.DATABASE

    def __init__(
        self,
        name: str,
        uri: str,
        auth: tuple[str, str],
        cypher: str,
        dom: DataType,
        cod: DataType,
        **params: Any,
    ):
        if GraphDatabase is None:
            raise Neo4jError("neo4j is not installed. Install with: pip install neo4j")

        super().__init__(name, dom, cod, query=cypher, **params)
        self.uri = uri
        self.auth = auth
        self._driver: Optional[Any] = None

    def _get_driver(self) -> Any:
        """Get or create Neo4j driver."""
        if self._driver is None:
            self._driver = GraphDatabase.driver(self.uri, auth=self.auth)
        return self._driver

    def execute_io_impl(self, data: Any) -> IO[Any]:
        """Return IO action for Cypher query."""

        def run_query():
            driver = self._get_driver()

            with driver.session() as session:
                # Prepare parameters:
                if isinstance(data, dict):
                    params = data
                else:
                    params = {"value": data}

                # Run query:
                result = session.run(self.query, **params)

                # Return first record:
                record = result.single()
                return dict(record) if record else None

        return IO(run_query)

    def close(self) -> None:
        """Close the driver."""
        if self._driver is not None:
            self._driver.close()
            self._driver = None


class Neo4jDB:
    """
    Neo4j database connection factory.

    Examples:
        >>> graph = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))
        >>> create_org = graph.query(
        ...     "CREATE (o:Organization {name: $name}) RETURN o",
        ...     dom=OrgName,
        ...     cod=GraphNode
        ... )
    """

    def __init__(self, uri: str, auth: tuple[str, str]):
        self.uri = uri
        self.auth = auth

    def query(
        self,
        cypher: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> Neo4jQuery:
        """Create a Cypher query morphism."""
        if name is None:
            name = f"neo4j_query_{hash(cypher) % 10000}"

        return Neo4jQuery(
            name=name,
            uri=self.uri,
            auth=self.auth,
            cypher=cypher,
            dom=dom,
            cod=cod,
            **params,
        )
```

#### Conditional Morphism

Create `/home/jane/Work/quiver/src/quiver/morphisms/conditional.py`:

```python
"""
Conditional branching morphisms.
"""

from typing import Callable, Any
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects.io import IO
from quiver.effects.effect import Effect, combine_effects


class Branch(Morphism):
    """
    Conditional branching morphism.

    Selects a branch based on a condition function and executes it.
    Effect is the union of all branch effects.

    Examples:
        >>> classify_title: Morphism[Bill, Classification]  # NETWORK
        >>> deep_classify: Morphism[Bill, Classification]   # NETWORK | IO
        >>> identity_class: Morphism[Classification, Classification]  # PURE

        >>> router = Branch(
        ...     condition=lambda c: "high" if c.confidence > 0.9 else "low",
        ...     branches={
        ...         "high": identity_class,
        ...         "low": deep_classify,
        ...     },
        ...     dom=Classification,
        ...     cod=Classification,
        ... )
        >>> # router.effect = PURE | (NETWORK | IO) = NETWORK | IO
    """

    def __init__(
        self,
        condition: Callable[[Any], str],
        branches: dict[str, Morphism],
        dom: DataType,
        cod: DataType,
        name: str = "branch",
    ):
        super().__init__(name, dom, cod)

        self.condition = condition
        self.branches = branches

        # Compute effect as union of all branches:
        self.effect = combine_effects(*[b.effect for b in branches.values()])

        # Verify all branches have same output type:
        first_cod = next(iter(branches.values())).cod
        for branch in branches.values():
            if branch.cod != first_cod:
                raise TypeError(
                    f"All branches must have same output type. "
                    f"Expected {first_cod}, got {branch.cod}"
                )

    def execute_io_impl(self, data: Any) -> IO[Any]:
        """Execute selected branch."""

        # Select branch (pure):
        branch_key = self.condition(data)

        if branch_key not in self.branches:
            raise ValueError(f"Unknown branch: {branch_key}")

        selected = self.branches[branch_key]

        # Return IO action for selected branch:
        return selected.execute_io(data)


def branch(
    condition: Callable[[Any], str],
    branches: dict[str, Morphism],
) -> Branch:
    """
    Convenience function to create a Branch morphism.

    Args:
        condition: Function that selects branch key from input
        branches: Dictionary mapping keys to morphisms

    Returns:
        Branch morphism

    Examples:
        >>> classify = branch(
        ...     condition=lambda c: c.label,
        ...     branches={
        ...         "ambiguous": deep_classify,
        ...         "clear": identity_morphism,
        ...     }
        ... )
    """
    # Infer types from branches:
    first = next(iter(branches.values()))
    dom = first.dom
    cod = first.cod

    return Branch(condition, branches, dom, cod)
```

#### Batch Processing

Create `/home/jane/Work/quiver/src/quiver/morphisms/batch.py`:

```python
"""
Batch processing with rate limiting.
"""

import time
from typing import Any
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects.io import IO
from quiver.effects.effect import Effect


class Batch(Morphism):
    """
    Batch processing morphism with rate limiting.

    Processes a list of items in batches with delays between batches.
    Effect is TIME (for delays) plus the inner morphism's effect.

    Type: List[S] --[TIME | E]--> List[T]
    where E is the effect of the inner morphism.

    Examples:
        >>> classify_one: Morphism[Bill, Classification]  # NETWORK
        >>> classify_batched = Batch(
        ...     inner=classify_one,
        ...     batch_size=100,
        ...     delay_ms=500
        ... )
        >>> # classify_batched.effect = TIME | NETWORK

        >>> action = classify_batched.execute_io(bills)
        >>> results = action.run()  # Processes with delays
    """

    def __init__(
        self,
        inner: Morphism,
        batch_size: int,
        delay_ms: int,
        name: str | None = None,
    ):
        # Effect is TIME (for delays) plus inner's effect:
        self.effect = Effect.TIME | inner.effect

        # Types:
        dom = DataType(f"List[{inner.dom.name}]", list)
        cod = DataType(f"List[{inner.cod.name}]", list)

        if name is None:
            name = f"batch_{inner.name}"

        super().__init__(name, dom, cod)

        self.inner = inner
        self.batch_size = batch_size
        self.delay_ms = delay_ms

    def execute_io_impl(self, items: list[Any]) -> IO[list[Any]]:
        """Return IO action for batched execution."""

        def run_batches():
            results = []

            for i in range(0, len(items), self.batch_size):
                batch = items[i : i + self.batch_size]

                # Process batch:
                for item in batch:
                    action = self.inner.execute_io(item)
                    result = action.run()
                    results.append(result)

                # Delay between batches (TIME effect):
                if i + self.batch_size < len(items):
                    time.sleep(self.delay_ms / 1000)

            return results

        return IO(run_batches)
```

### Step 6: Add Tests

Create `/home/jane/Work/quiver/tests/unit/test_io_monad.py`:

```python
"""
Tests for IO monad.
"""

from quiver.effects.io import IO, pure, sequence, traverse


def test_io_defers_execution():
    """IO actions don't execute until run() is called."""
    executed = []

    action = IO(lambda: executed.append(1))

    # Not executed yet:
    assert executed == []

    # Execute:
    action.run()
    assert executed == [1]


def test_io_map():
    """IO.map is functorial."""
    action = IO(lambda: 5)
    doubled = action.map(lambda x: x * 2)

    assert doubled.run() == 10


def test_io_flat_map():
    """IO.flat_map sequences effects."""
    action1 = IO(lambda: 5)
    action2 = lambda x: IO(lambda: x * 2)

    result = action1.flat_map(action2)
    assert result.run() == 10


def test_io_sequence():
    """Sequence operator chains effects."""
    executed = []

    action1 = IO(lambda: executed.append(1))
    action2 = IO(lambda: executed.append(2))

    both = action1 >> action2

    # Not executed:
    assert executed == []

    # Execute:
    both.run()
    assert executed == [1, 2]


def test_pure():
    """pure lifts values into IO."""
    action = pure(42)
    assert action.run() == 42


def test_sequence_list():
    """sequence runs a list of actions."""
    actions = [IO(lambda i=i: i) for i in range(5)]
    all_results = sequence(actions)

    assert all_results.run() == [0, 1, 2, 3, 4]


def test_monad_laws():
    """IO satisfies monad laws."""
    # Left identity:
    x = 5
    f = lambda n: IO(lambda: n * 2)
    assert pure(x).flat_map(f).run() == f(x).run()

    # Right identity:
    io = IO(lambda: 42)
    assert io.flat_map(pure).run() == io.run()

    # Associativity:
    g = lambda n: IO(lambda: n + 1)
    lhs = io.flat_map(f).flat_map(g).run()
    rhs = io.flat_map(lambda x: f(x).flat_map(g)).run()
    assert lhs == rhs
```

Create `/home/jane/Work/quiver/tests/unit/test_effects.py`:

```python
"""
Tests for effect tracking.
"""

from quiver.effects.effect import Effect, combine_effects, subsumes
from quiver.morphisms import Transform, APICall, DatabaseQuery


def test_effect_combination():
    """Effects combine with | operator."""
    assert Effect.PURE | Effect.IO == Effect.IO
    assert Effect.IO | Effect.NETWORK == Effect.IO | Effect.NETWORK


def test_combine_effects():
    """combine_effects takes union of all effects."""
    result = combine_effects(Effect.IO, Effect.NETWORK, Effect.PURE)
    assert result == Effect.IO | Effect.NETWORK


def test_subsumes():
    """subsumes checks if one effect contains another."""
    assert subsumes(Effect.IO | Effect.NETWORK, Effect.IO)
    assert not subsumes(Effect.IO, Effect.NETWORK)


def test_morphism_effect_tracking():
    """Morphisms track their effects."""
    t = Transform("double", ..., ...)
    assert t.effect == Effect.PURE

    a = APICall("fetch", ..., ...)
    assert a.effect == Effect.NETWORK

    d = DatabaseQuery("query", ..., ...)
    assert d.effect == Effect.DATABASE


def test_composition_propagates_effects():
    """Composition propagates effects."""
    pure1 = Transform("f", ..., ...)
    pure2 = Transform("g", ..., ...)

    composed_pure = pure1 >> pure2
    assert composed_pure.effect == Effect.PURE

    effectful = APICall("fetch", ..., ...)
    composed_effectful = pure1 >> effectful

    assert composed_effectful.effect == Effect.NETWORK
```

---

## Migration Guide for Users

### Before (v0.1.x):

```python
from quiver import Transform, execute

# Define morphism:
double = Transform(lambda x: x * 2)

# Execute immediately:
result = double.execute(5)
print(result)  # 10
```

### After (v0.2.x):

```python
from quiver import Transform, execute

# Define morphism (same):
double = Transform(lambda x: x * 2)

# Option 1: Use execute_io() and run():
action = double.execute_io(5)  # Returns IO[int]
result = action.run()           # Executes
print(result)  # 10

# Option 2: Use execute() (deprecated but still works):
result = double.execute(5)  # Works, but deprecated
print(result)  # 10
```

### Composing with Effects:

```python
from quiver import Transform
from quiver.connectors import PostgresDB

db = PostgresDB("postgresql://localhost/mydb")

# Pure transform:
transform = Transform(lambda x: x * 2)
print(transform.effect)  # Effect.PURE

# Effectful query:
query = db.query_one("SELECT * FROM users WHERE id = %(id)s", ...)
print(query.effect)  # Effect.DATABASE

# Compose:
pipeline = query >> transform

# Effect is propagated:
print(pipeline.effect)  # Effect.DATABASE

# Execute:
action = pipeline.execute_io(123)
user = action.run()
```

---

## Performance Considerations

### Overhead of IO Monad

Each IO action adds:
- One lambda allocation
- One function call overhead

**Benchmark:**

```python
import time

# Direct execution:
start = time.time()
for _ in range(1000000):
    result = double.execute(5)
elapsed_direct = time.time() - start

# IO monad execution:
start = time.time()
for _ in range(1000000):
    result = double.execute_io(5).run()
elapsed_io = time.time() - start

print(f"Direct: {elapsed_direct:.3f}s")
print(f"IO: {elapsed_io:.3f}s")
print(f"Overhead: {(elapsed_io / elapsed_direct - 1) * 100:.1f}%")
```

Expected overhead: < 5% for trivial operations.
For real morphisms (API calls, database queries), overhead is negligible.

---

## Documentation Updates

### User Guide Section: "Understanding Effects"

```markdown
# Understanding Effects in Quiver

Quiver tracks which morphisms have side effects and which are pure.

## Effect Types

- **PURE**: No side effects (pure functions)
- **IO**: File system access
- **NETWORK**: HTTP/API calls
- **DATABASE**: Database queries
- **RANDOM**: Non-deterministic operations
- **TIME**: Time-dependent operations

## Checking Effects

```python
from quiver.effects.effect import Effect

# Pure morphism:
transform = Transform(lambda x: x * 2)
assert transform.effect == Effect.PURE

# Effectful morphism:
query = db.query("SELECT * FROM users")
assert query.effect == Effect.DATABASE
```

## Effect Propagation

Effects propagate through composition:

```python
# pure >> pure = pure
f = Transform(...)
g = Transform(...)
h = f >> g
assert h.effect == Effect.PURE

# pure >> effectful = effectful
i = APICall(...)
j = f >> i
assert j.effect == Effect.NETWORK

# effectful >> effectful = union
k = j >> query
assert k.effect == Effect.NETWORK | Effect.DATABASE
```

## The IO Monad

Quiver uses the IO monad to separate description of effects from execution:

```python
# Building IO actions is pure:
action = query.execute_io(user_id)  # Returns IO[User]

# Executing IO actions is impure:
user = action.run()  # Actually queries database
```

This separation allows:
1. Pure composition of effectful pipelines
2. Testing without mocking
3. Effect tracking at compile time
4. Optimization of pure code
```

---

## Checklist for Implementation

- [ ] Add `quiver/effects/io.py` with IO monad
- [ ] Add `quiver/effects/effect.py` with Effect enum
- [ ] Update `Morphism` base class with `execute_io()` and `effect` field
- [ ] Update all morphism types with `effect` declarations
- [ ] Add `Branch` morphism for conditionals
- [ ] Add `Batch` morphism for batching
- [ ] Add Neo4j connector
- [ ] Add tests for IO monad
- [ ] Add tests for effect tracking
- [ ] Update documentation
- [ ] Write migration guide
- [ ] Benchmark performance overhead
- [ ] Update examples to use `execute_io()`
- [ ] Deprecate `execute()` with warnings

---

## Timeline

**Week 1:**
- Implement IO monad
- Implement Effect enum
- Add tests

**Week 2:**
- Update Morphism base class
- Update existing morphism types
- Ensure backward compatibility

**Week 3:**
- Add Threadbare features (Branch, Batch, Neo4j)
- Add tests for new features
- Update documentation

**Week 4:**
- Performance benchmarks
- Migration guide
- Update examples

**Total:** 4 weeks to v0.2.0 release with IO monad and effect tracking.
