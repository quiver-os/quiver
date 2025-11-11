# Composition Flattening: Architectural Analysis & Solutions

**Date**: 2025-11-09
**Context**: PostgreSQL backend development - understanding why filters don't appear in compiled SQL

---

## The Problem: Composition Flattening

### What's Happening?

When you compose two `InMemoryRelationalMorphism` objects, the result is a **new flattened morphism** that represents the direct relation, losing the intermediate structure:

```python
# Define two relations
codes_for = InMemoryRelationalMorphism("codes_for", Gene, Protein)
associated_with = InMemoryRelationalMorphism("associated_with", Protein, Disease)

# Compose them
gene_to_disease = codes_for >> associated_with

# What you get:
print(type(gene_to_disease))
# → InMemoryRelationalMorphism (not a composition!)

print(gene_to_disease.dom, "→", gene_to_disease.cod)
# → Gene → Disease (Protein is gone!)

print(hasattr(gene_to_disease, 'left'))
# → False (no composition structure preserved)
```

### Why This Happens

Look at `InMemoryRelationalMorphism.__rshift__()` (lines 221-250 of `backends/memory.py`):

```python
def __rshift__(self, other):
    # Call parent to get the composed RelationalMorphism
    composed = super().__rshift__(other)  # ← Creates new RelationalMorphism

    # Create NEW in-memory morphism for the composition
    result = InMemoryRelationalMorphism(
        name=composed.name,
        dom=composed.dom,      # Gene
        cod=composed.cod,      # Disease (Protein is lost!)
        # ...
    )

    # Store components for execution
    result._is_composition = True
    result._left_morphism = self
    result._right_morphism = other

    return result  # ← Returns flattened morphism
```

The parent's `__rshift__()` method (lines 316-324 of `morphism.py`) creates:

```python
return RelationalMorphism(
    name=f"{self.name} >> {other.name}",
    dom=self.dom,      # Source domain
    cod=other.cod,     # Target codomain
    # ... NO left/right attributes!
)
```

**Key insight**: The composition creates a **direct A → C morphism**, not a structured composition object with `left` and `right` components.

### The Impact on SQL Compilation

When compiling with filters:

```python
gene_filter = Filter(Gene, Q.chromosome == "17")
codes_for = InMemoryRelationalMorphism("codes_for", Gene, Protein)
associated_with = InMemoryRelationalMorphism("associated_with", Protein, Disease)

query = gene_filter >> codes_for >> associated_with
```

**What happens**:

1. `gene_filter >> codes_for` creates a new `RelationalMorphism(Gene → Protein)` (flattened)
2. That result `>> associated_with` creates another new `RelationalMorphism(Gene → Disease)` (flattened again)
3. The **filter information is lost** because the flattened morphism doesn't track it
4. PostgreSQL backend receives a plain `InMemoryRelationalMorphism("...", Gene, Disease)` with no filter

**Generated SQL**:
```sql
SELECT d2.*
FROM genes g1
JOIN genes_diseases j3
  ON g1.id = j3.gene_id
JOIN diseases d2
  ON j3.disease_id = d2.id
-- WHERE clause is missing!
```

---

## Why Flattening Exists

Flattening is **good for in-memory execution**:

### Advantages

1. **Execution Efficiency**: The composition is executed step-by-step via `_execute_composition()`:
   ```python
   def _execute_composition(self, data):
       # Execute left, then right
       intermediate = self._left_morphism.execute(data)  # Gene → Protein
       return self._right_morphism.execute(intermediate)  # Protein → Disease
   ```

2. **Simple Type Interface**: User sees `InMemoryRelationalMorphism(Gene → Disease)`, not a complex composition object

3. **Memory Efficiency**: No need to maintain deep composition trees for simple queries

### Disadvantages

1. **SQL Compilation Loses Structure**: Backend can't see intermediate types or filters
2. **Optimization Harder**: Can't rewrite compositions algebraically
3. **Debugging Difficult**: Can't inspect composition chain
4. **Filter Propagation Fails**: Filters in compositions are invisible to backends

---

## Solutions

### Solution 1: Preserve Composition Structure (Recommended)

**Idea**: Don't flatten compositions. Keep `left` and `right` attributes.

#### Implementation

Create a new `ComposedMorphism` class:

```python
class ComposedMorphism(RelationalMorphism):
    """
    Represents a composition that preserves structure.

    Unlike flattened morphisms, this keeps the left/right chain
    visible for inspection, optimization, and backend compilation.
    """

    def __init__(self, left: RelationalMorphism, right: RelationalMorphism):
        # Validate types match
        if left.cod != right.dom:
            raise TypeError(f"Cannot compose: {left.cod} != {right.dom}")

        # Compute composed properties
        result_cardinality = self._compose_cardinalities(
            left.cardinality, right.cardinality
        )

        super().__init__(
            name=f"({left.name} >> {right.name})",
            dom=left.dom,
            cod=right.cod,
            cardinality=result_cardinality,
            cost=left.cost + right.cost,
            latency=left.latency + right.latency,
        )

        # PRESERVE STRUCTURE
        self.left = left
        self.right = right

    def execute_impl(self, data):
        """Execute composition: left then right."""
        intermediate = self.left.execute(data)

        # Handle different cardinalities
        if isinstance(intermediate, set):
            results = set()
            for value in intermediate:
                result = self.right.execute(value)
                if isinstance(result, set):
                    results.update(result)
                elif result is not None:
                    results.add(result)
            return results
        else:
            if intermediate is None:
                return None if self.cardinality in (...) else set()
            return self.right.execute(intermediate)

    def flatten(self) -> RelationalMorphism:
        """
        Convert to flattened morphism for optimization.

        This is an explicit operation, not automatic.
        """
        # Recursively flatten
        left_flat = self.left.flatten() if hasattr(self.left, 'flatten') else self.left
        right_flat = self.right.flatten() if hasattr(self.right, 'flatten') else self.right

        # Create direct relation if both are simple
        if isinstance(left_flat, InMemoryRelationalMorphism) and \
           isinstance(right_flat, InMemoryRelationalMorphism):
            # Compute direct relation data
            direct_data = {}
            for source in left_flat.get_all_sources():
                intermediates = left_flat.execute(source)
                targets = set()
                for intermediate in intermediates:
                    targets.update(right_flat.execute(intermediate))
                if targets:
                    direct_data[source] = targets

            return InMemoryRelationalMorphism(
                name=self.name,
                dom=self.dom,
                cod=self.cod,
                relation_data=direct_data,
                cardinality=self.cardinality,
            )

        # Can't flatten - return self
        return self
```

Update `InMemoryRelationalMorphism.__rshift__()`:

```python
def __rshift__(self, other):
    """Compose with structure preservation."""
    if isinstance(other, RelationalMorphism):
        # Return composed morphism that preserves structure
        return ComposedMorphism(self, other)

    # Fall back to parent
    return super().__rshift__(other)
```

#### Benefits

✅ **PostgreSQL backend can traverse composition chain**:
```python
def _compile_composition(self, morphism: ComposedMorphism) -> str:
    # Compile left
    left_sql = self.compile(morphism.left)

    # Compile right
    right_sql = self.compile(morphism.right)

    # Combine with proper JOINs
    return self._merge_queries(left_sql, right_sql)
```

✅ **Filters are preserved**:
```python
query = gene_filter >> codes_for >> associated_with
# query.left = gene_filter >> codes_for
# query.left.left = gene_filter  ← Still accessible!
```

✅ **Optimization can rewrite structure**:
```python
# Optimize: (Filter >> R) >> S  →  Filter >> (R >> S)
if isinstance(query.left, ComposedMorphism):
    if isinstance(query.left.left, Filter):
        filter = query.left.left
        rest = query.left.right >> query.right
        optimized = filter >> rest
```

✅ **Explicit flattening when desired**:
```python
# Keep structure for compilation
query = gene_filter >> codes_for >> associated_with

# Flatten for faster in-memory execution
fast_query = query.flatten()
```

#### Drawbacks

⚠️ **More complex type hierarchy**
⚠️ **Slightly slower for simple in-memory queries** (traverse chain)
⚠️ **Breaking change** (but can be opt-in with flag)

---

### Solution 2: Add Metadata to Track Composition

**Idea**: Keep flattened morphisms but add metadata tracking the original chain.

#### Implementation

```python
class InMemoryRelationalMorphism(RelationalMorphism):
    def __init__(self, ...):
        # ... existing code ...

        # Track composition metadata
        self._composition_chain: Optional[List[RelationalMorphism]] = None
        self._filters: List[Filter] = []

    def __rshift__(self, other):
        composed = super().__rshift__(other)

        if isinstance(other, InMemoryRelationalMorphism):
            result = InMemoryRelationalMorphism(...)

            # Mark as composition
            result._is_composition = True
            result._left_morphism = self
            result._right_morphism = other

            # TRACK COMPOSITION CHAIN
            result._composition_chain = [
                *(self._composition_chain or [self]),
                other
            ]

            # COLLECT FILTERS
            result._filters = [
                *self._filters,
                *other._filters,
            ]

            return result

        return composed
```

Update `Filter` to register itself:

```python
class Filter(RelationalMorphism):
    def __init__(self, type_obj, predicate, name=None, **kwargs):
        super().__init__(...)
        self._filters = [self]  # Register self
```

PostgreSQL backend can then access filters:

```python
def _compile_generic_relation(self, morphism: Any) -> str:
    # ... generate base SQL ...

    # Add filters if available
    if hasattr(morphism, '_filters') and morphism._filters:
        filter_conditions = []
        for f in morphism._filters:
            if f.can_compile():
                filter_conditions.append(f.compile_sql(source_alias))

        if filter_conditions:
            where_clause = " AND ".join(filter_conditions)
            sql = f"{sql}\nWHERE {where_clause}"

    return sql
```

#### Benefits

✅ **Minimal code changes** (add metadata tracking)
✅ **Backward compatible** (existing code works)
✅ **Filters accessible** to backends
✅ **No performance impact** on in-memory execution

#### Drawbacks

⚠️ **Metadata can get stale** (need careful maintenance)
⚠️ **Doesn't help with general composition rewriting**
⚠️ **Filters only** - doesn't solve broader structure preservation

---

### Solution 3: Two-Level Architecture

**Idea**: Separate logical representation from execution representation.

#### Implementation

```python
# Logical layer - preserves structure
class LogicalComposition(RelationalMorphism):
    """Logical representation for planning and compilation."""
    def __init__(self, left, right):
        self.left = left
        self.right = right
        # ... compute properties ...

    def to_physical(self) -> RelationalMorphism:
        """Convert to physical execution plan."""
        # Flatten for in-memory execution
        return InMemoryRelationalMorphism(...)

# Physical layer - optimized for execution
class PhysicalMorphism(RelationalMorphism):
    """Physical execution plan."""
    # ... existing InMemoryRelationalMorphism code ...
```

User interface:

```python
# Build logical query
query = gene_filter >> codes_for >> associated_with
# → LogicalComposition

# Compile to SQL
sql = postgresql_backend.compile(query)
# → Backend sees full structure

# Execute in-memory
result = query.to_physical().execute(data)
# → Uses flattened version
```

#### Benefits

✅ **Best of both worlds**: Structure for compilation, flat for execution
✅ **Clear separation of concerns**
✅ **Optimization at logical level**
✅ **Multiple backends can share logical layer**

#### Drawbacks

⚠️ **Significant refactoring required**
⚠️ **More complex architecture**
⚠️ **Need to maintain two representations**

---

### Solution 4: Backend-Specific Compilation Hints

**Idea**: Add explicit hints for backends when creating queries.

#### Implementation

```python
class QueryBuilder:
    """Builder for creating backend-optimized queries."""

    def __init__(self, backend: Backend):
        self.backend = backend
        self.operations = []

    def filter(self, type_obj, predicate):
        self.operations.append(('filter', type_obj, predicate))
        return self

    def then(self, relation):
        self.operations.append(('compose', relation))
        return self

    def build(self):
        """Build query for in-memory execution."""
        # ... flatten operations ...

    def compile(self):
        """Compile to backend query language."""
        return self.backend.compile_operations(self.operations)


# Usage
query_builder = QueryBuilder(postgresql_backend)
query = (query_builder
    .filter(Gene, Q.chromosome == "17")
    .then(codes_for)
    .then(associated_with)
)

# Compile to SQL
sql = query.compile()  # Has full operation list

# Execute in-memory
result = query.build().execute(data)  # Has flattened morphism
```

#### Benefits

✅ **Explicit about backend needs**
✅ **No changes to existing morphism classes**
✅ **Easy to add backend-specific optimizations**

#### Drawbacks

⚠️ **Different API from normal composition**
⚠️ **Users need to know when to use builder vs `>>`**
⚠️ **Doesn't solve problem for existing code**

---

## Recommendation: Solution 1 (Structure Preservation)

### Why?

1. **Mathematically Sound**: Composition is a fundamental operation that should be observable
2. **Enables Optimization**: Algebraic rewriting requires structural access
3. **Backend Agnostic**: Works for all backends (SQL, Cypher, SPARQL)
4. **Future-Proof**: Enables query planning, cost estimation, federated queries

### Implementation Plan

#### Phase 1: Add `ComposedMorphism` (Non-Breaking)

```python
# Add new class
class ComposedMorphism(RelationalMorphism):
    # ... implementation above ...

# Add flag to control behavior
class InMemoryRelationalMorphism(RelationalMorphism):
    PRESERVE_STRUCTURE = False  # Default: old behavior

    def __rshift__(self, other):
        if InMemoryRelationalMorphism.PRESERVE_STRUCTURE:
            # New behavior
            return ComposedMorphism(self, other)
        else:
            # Old behavior (flattened)
            # ... existing code ...
```

#### Phase 2: Update Backends to Handle Both

```python
class PostgreSQLBackend(Backend):
    def compile(self, morphism):
        if isinstance(morphism, ComposedMorphism):
            return self._compile_composition(morphism)
        elif isinstance(morphism, InMemoryRelationalMorphism):
            if morphism._is_composition:
                # Handle old-style flattened composition
                return self._compile_generic_relation(morphism)
            else:
                return self._compile_base_relation(morphism)
        # ...
```

#### Phase 3: Enable by Default

```python
# After testing, flip the flag
InMemoryRelationalMorphism.PRESERVE_STRUCTURE = True
```

#### Phase 4: Deprecate Flattening

```python
# Add warning
if not InMemoryRelationalMorphism.PRESERVE_STRUCTURE:
    warnings.warn(
        "Composition flattening is deprecated. "
        "Set PRESERVE_STRUCTURE=True",
        DeprecationWarning
    )
```

---

## Testing Strategy

### Test Cases

1. **Structure Preservation**:
   ```python
   query = r1 >> r2 >> r3
   assert hasattr(query, 'left')
   assert hasattr(query, 'right')
   assert query.left.left == r1
   ```

2. **Filter Visibility**:
   ```python
   query = gene_filter >> codes_for
   # Backend can see the filter
   sql = backend.compile(query)
   assert "WHERE" in sql
   assert "chromosome = '17'" in sql
   ```

3. **Execution Correctness**:
   ```python
   # Structured composition should execute same as flattened
   structured = r1 >> r2
   flattened = structured.flatten()

   assert structured.execute(data) == flattened.execute(data)
   ```

4. **Performance** (ensure no major regression):
   ```python
   # Benchmark: structured vs flattened
   timeit(lambda: structured.execute(data))
   timeit(lambda: flattened.execute(data))
   ```

---

## Examples: Before & After

### Before (Current - Flattened)

```python
gene_filter = Filter(Gene, Q.chromosome == "17")
query = gene_filter >> codes_for >> associated_with

# Type
print(type(query))
# → InMemoryRelationalMorphism

# Structure
print(hasattr(query, 'left'))
# → False

# SQL compilation
sql = backend.compile(query)
print(sql)
# → SELECT d2.* FROM genes g1 JOIN ... (no WHERE clause!)
```

### After (Structure Preserved)

```python
gene_filter = Filter(Gene, Q.chromosome == "17")
query = gene_filter >> codes_for >> associated_with

# Type
print(type(query))
# → ComposedMorphism

# Structure
print(hasattr(query, 'left'))
# → True

print(query.left)
# → ComposedMorphism(gene_filter >> codes_for)

print(query.left.left)
# → Filter(Gene, Q.chromosome == "17")

# SQL compilation
sql = backend.compile(query)
print(sql)
# → SELECT d4.*
#   FROM genes g1
#   JOIN gene_protein j2 ON g1.id = j2.gene_id
#   JOIN proteins p3 ON j2.protein_id = p3.id
#   JOIN protein_disease j5 ON p3.id = j5.protein_id
#   JOIN diseases d4 ON j5.disease_id = d4.id
#   WHERE g1.chromosome = '17'
```

---

## Summary

**The Problem**: Composition flattening loses structure needed for SQL compilation

**Root Cause**: `InMemoryRelationalMorphism.__rshift__()` creates new flattened morphism

**Best Solution**: Preserve composition structure with `ComposedMorphism` class

**Implementation**: Non-breaking addition with gradual migration path

**Benefits**: Better SQL, enables optimization, mathematically sound

**Next Steps**: Implement `ComposedMorphism` with feature flag for testing
