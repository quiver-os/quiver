# Composition Architecture: Understanding the Limitation

**Quick Summary**: When you compose relations like `gene_filter >> codes_for >> associated_with`, the result is a **flattened morphism** that loses the intermediate types and filters, making SQL compilation incomplete.

---

## The Core Issue

### What Happens Now

```python
gene_filter = Filter(Gene, Q.chromosome == "17")
codes_for = InMemoryRelationalMorphism("codes_for", Gene, Protein)
associated_with = InMemoryRelationalMorphism("associated_with", Protein, Disease)

query = gene_filter >> codes_for >> associated_with

# Result: Plain RelationalMorphism(Gene → Disease)
# - No .left or .right attributes
# - Protein type is lost
# - Filter is lost
# - Backend can't see the composition structure
```

### What We Get in SQL

```sql
SELECT d2.*
FROM genes g1
JOIN genes_diseases j3
  ON g1.id = j3.gene_id
JOIN diseases d2
  ON j3.disease_id = d2.id
-- No WHERE clause!
-- No protein table!
```

### What We Want in SQL

```sql
SELECT d4.*
FROM genes g1
WHERE g1.chromosome = '17'          -- ← Filter!
JOIN gene_protein j2
  ON g1.id = j2.gene_id
JOIN proteins p3                    -- ← Intermediate type!
  ON j2.protein_id = p3.id
JOIN protein_disease j5
  ON p3.id = j5.protein_id
JOIN diseases d4
  ON j5.disease_id = d4.id
```

---

## Why This Happens

The `RelationalMorphism.__rshift__()` method (lines 279-327 in `morphism.py`) creates a **new flattened morphism**:

```python
def __rshift__(self, other):
    if isinstance(other, RelationalMorphism):
        return RelationalMorphism(
            name=f"{self.name} >> {other.name}",
            dom=self.dom,      # Start domain
            cod=other.cod,     # End codomain
            # NO left/right attributes!
        )
```

This is by design for **simplicity and efficiency**, but it makes **backend compilation impossible**.

---

## Why Flattening Was Chosen

**Good for in-memory execution**:
- ✅ Simple type interface
- ✅ Lower memory usage
- ✅ Efficient execution (via hidden `_left/_right` attributes)

**Bad for compilation**:
- ❌ Structure is invisible to backends
- ❌ Can't extract filters
- ❌ Can't see intermediate types
- ❌ Can't optimize queries
- ❌ Hard to debug

---

## Recommended Solution: Structure Preservation

### Create `ComposedMorphism` Class

Add a new class that **preserves composition structure**:

```python
class ComposedMorphism(RelationalMorphism):
    """
    Composition that preserves structure for compilation.

    Unlike flattened morphisms, this exposes left/right
    components publicly so backends can traverse and compile.
    """

    def __init__(self, left: RelationalMorphism, right: RelationalMorphism):
        # Validate
        if left.cod != right.dom:
            raise TypeError(f"Cannot compose: {left.cod} != {right.dom}")

        # Initialize with computed properties
        super().__init__(
            name=f"({left.name} >> {right.name})",
            dom=left.dom,
            cod=right.cod,
            cardinality=self._compose_cardinalities(left, right),
            cost=left.cost + right.cost,
            latency=left.latency + right.latency,
        )

        # PUBLIC attributes - backends can access
        self.left = left
        self.right = right

    def execute_impl(self, data):
        """Execute: left then right."""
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
```

### Update Composition Operator

```python
class RelationalMorphism:
    def __rshift__(self, other):
        if isinstance(other, RelationalMorphism):
            # Return structured composition
            return ComposedMorphism(self, other)

        # Fall back to parent
        return super().__rshift__(other)
```

### Update Backend to Traverse Structure

```python
class PostgreSQLBackend:
    def compile(self, morphism):
        if isinstance(morphism, ComposedMorphism):
            # Traverse structure!
            return self._compile_composition(morphism)
        # ...

    def _compile_composition(self, morphism: ComposedMorphism) -> str:
        """Compile composition by traversing left/right."""
        # Recursively compile left
        left_sql = self.compile(morphism.left)

        # Extract filters from left side
        filters = self._extract_filters(morphism.left)

        # Recursively compile right
        right_sql = self.compile(morphism.right)

        # Combine with proper JOINs
        return self._merge_queries(left_sql, right_sql, filters)
```

---

## Benefits of Structure Preservation

### 1. Complete SQL Compilation

Backend can now:
- ✅ Traverse composition tree
- ✅ Find filters at any level
- ✅ See all intermediate types
- ✅ Generate proper JOIN chains
- ✅ Add WHERE clauses correctly

### 2. Query Optimization

Can apply algebraic rewrite rules:

```python
# Before: (Filter >> R) >> S
# After:  Filter >> (R >> S)  [associativity]

# Before: R >> (S ∩ T)
# After:  (R >> S) ∩ (R >> T)  [distributivity]
```

### 3. Better Debugging

```python
# Can inspect structure
query = gene_filter >> codes_for >> associated_with

print(query.left)       # → gene_filter >> codes_for
print(query.left.left)  # → Filter(Gene, Q.chromosome == "17")
print(query.right)      # → associated_with

# Can visualize
query.visualize()       # → Shows composition tree
```

### 4. Multiple Backends

Same query compiles to:

```python
# PostgreSQL
postgresql_backend.compile(query)
# → SQL with WHERE and JOINs

# Neo4j
neo4j_backend.compile(query)
# → Cypher with WHERE and MATCH clauses

# SPARQL
sparql_backend.compile(query)
# → SPARQL with FILTER and graph patterns
```

---

## Migration Path (Non-Breaking)

### Phase 1: Add `ComposedMorphism` with Feature Flag

```python
# Add new class
class ComposedMorphism(RelationalMorphism):
    # ... implementation ...

# Add configuration
class RelationalMorphism:
    # Class variable to control behavior
    PRESERVE_COMPOSITION_STRUCTURE = False  # Default: old behavior

    def __rshift__(self, other):
        if isinstance(other, RelationalMorphism):
            if RelationalMorphism.PRESERVE_COMPOSITION_STRUCTURE:
                # NEW: Return structured
                return ComposedMorphism(self, other)
            else:
                # OLD: Return flattened
                return RelationalMorphism(...)
```

### Phase 2: Update Backends (Support Both)

```python
class PostgreSQLBackend:
    def compile(self, morphism):
        # Handle new structured compositions
        if isinstance(morphism, ComposedMorphism):
            return self._compile_structured_composition(morphism)

        # Handle old flattened compositions
        elif isinstance(morphism, RelationalMorphism):
            return self._compile_generic_relation(morphism)
```

### Phase 3: Test with Flag Enabled

```python
# In tests
RelationalMorphism.PRESERVE_COMPOSITION_STRUCTURE = True

# Run all tests
pytest tests/

# Check performance
python benchmarks/composition_benchmark.py
```

### Phase 4: Enable by Default

```python
# Change default
class RelationalMorphism:
    PRESERVE_COMPOSITION_STRUCTURE = True  # ← New default
```

### Phase 5: Deprecate Flattening

```python
def __rshift__(self, other):
    if isinstance(other, RelationalMorphism):
        if not RelationalMorphism.PRESERVE_COMPOSITION_STRUCTURE:
            warnings.warn(
                "Composition flattening is deprecated and will be removed in v2.0. "
                "Set PRESERVE_COMPOSITION_STRUCTURE=True",
                DeprecationWarning,
                stacklevel=2
            )
        # ...
```

---

## Alternative Solutions

### Option 2: Metadata Tracking (Simpler)

Add metadata to track filters without changing structure:

```python
class RelationalMorphism:
    def __init__(self, ...):
        # Track filters applied to this morphism
        self._filters: List[Filter] = []

    def __rshift__(self, other):
        # Collect filters from both sides
        result._filters = [*self._filters, *other._filters]
```

**Pros**: Minimal changes, backward compatible
**Cons**: Doesn't help with intermediate types or general optimization

### Option 3: Two-Level Architecture (Most Ambitious)

Separate logical and physical representations:

```python
# Logical: for planning and compilation
logical_query = LogicalComposition(...)

# Physical: for execution
physical_query = logical_query.to_physical()

# Backends use logical
sql = backend.compile(logical_query)

# Execution uses physical
result = physical_query.execute(data)
```

**Pros**: Best of both worlds, clear separation
**Cons**: Significant refactoring, more complex

### Option 4: Query Builder (Most Explicit)

Use builder pattern for backend-targeted queries:

```python
builder = QueryBuilder(postgresql_backend)
query = (builder
    .filter(Gene, Q.chromosome == "17")
    .then(codes_for)
    .then(associated_with)
)

# Compiles with full information
sql = query.compile()
```

**Pros**: Explicit, no changes to existing code
**Cons**: Different API, users need to choose when to use it

---

## Recommendation

**Implement Option 1: Structure Preservation with `ComposedMorphism`**

### Reasons:

1. **Mathematically Sound**: Composition should be inspectable
2. **Enables Full Compilation**: All backends benefit
3. **Future-Proof**: Enables optimization and query planning
4. **Non-Breaking**: Feature flag allows gradual migration
5. **Most Complete**: Solves all problems, not just filters

### Timeline:

- **Week 1**: Implement `ComposedMorphism` class
- **Week 2**: Update backends to handle both types
- **Week 3**: Test with feature flag enabled
- **Week 4**: Performance benchmarking
- **Week 5**: Enable by default (if tests pass)
- **Week 6**: Deprecate flattening

---

## Key Takeaways

1. **Current behavior flattens compositions**, losing structure needed for compilation
2. **Flattening was chosen for execution efficiency**, but hurts compilation
3. **Structure preservation solves the problem** while maintaining performance
4. **Migration can be non-breaking** with feature flag approach
5. **Benefits extend beyond SQL** - enables optimization, debugging, multi-backend support

---

## Resources

- **Detailed Analysis**: `COMPOSITION_FLATTENING_ANALYSIS.md`
- **Visual Diagram**: `composition_flattening_diagram.txt`
- **Demo Code**: `examples/experimental/composition_structure_demo.py`

---

## Questions?

Run the demo to see the problem in action:

```bash
uv run python examples/experimental/composition_structure_demo.py
```

This will show:
- What happens with composition flattening
- The SQL that gets generated (incomplete)
- What we want instead
- How the solution would work
