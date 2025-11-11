# Intermediate Results: The Missing RETURN Statement

**Your Insight**: "In Neo4j I can return any combination of (a, b, c) or the whole path p. We need the equivalent of a RETURN statement."

**Core Issue**: Current framework is purely functional (A → B), but real queries need to project/select what to return.

---

## The Problem

### Current: Purely Functional

```python
query = gene_filter >> codes_for >> associated_with
# Type: Gene → Disease

result = query.execute("BRCA1")
# → {"breast_cancer", "ovarian_cancer"}
# Protein was computed but discarded!
```

### What We Want: Projectible Results

```cypher
-- Neo4j
MATCH p=(a:Gene)-[:CODES_FOR]->(b:Protein)-[:ASSOCIATED_WITH]->(c:Disease)
WHERE a.chromosome = "17"
RETURN a, b, c          -- Return all three
-- OR: RETURN a, c      -- Just Gene and Disease
-- OR: RETURN p         -- Whole path
-- OR: RETURN b.name    -- Just protein name
```

**Translation to Quiver**:
```python
query = gene_filter >> codes_for >> associated_with

# What we need:
result = query.execute("BRCA1", return_='all')
# → {
#     'gene': Gene("BRCA1"),
#     'protein': Protein("BRCA1_protein"),
#     'disease': Disease("breast_cancer")
#   }
```

---

## Why This Matters

### 1. Real-World Use Cases

**Biomedical Research**:
```python
# Find diseases linked to BRCA1, but also show the proteins
# (to understand the mechanistic pathway)
query = gene_filter >> codes_for >> associated_with
result = query.execute("BRCA1", return_=['gene', 'protein', 'disease'])
```

**Drug Discovery**:
```python
# Find drugs for a disease, tracking the target protein
query = disease_filter >> targets_protein >> bound_by_drug
result = query.execute(disease, return_=['protein', 'drug'])
# Need protein to understand mechanism of action!
```

### 2. Debugging & Inspection

```python
# Check intermediate results to debug why query returns unexpected data
query = filter1 >> rel1 >> filter2 >> rel2
result = query.execute(data, return_='all', debug=True)

# See where data is being filtered out
print(f"After filter1: {len(result['intermediate_1'])}")
print(f"After rel1: {len(result['intermediate_2'])}")
```

### 3. Efficient Queries

```python
# Instead of running two separate queries:
diseases = (codes_for >> associated_with).execute(gene)
proteins = codes_for.execute(gene)

# Run once, return both:
result = (codes_for >> associated_with).execute(
    gene,
    return_=['intermediate', 'output']
)
proteins = result['intermediate']
diseases = result['output']
```

---

## Connection to Composition Flattening

**Key Insight**: This problem is **deeply related** to composition flattening!

If we had **structure-preserving composition** (`ComposedMorphism`), we could:

1. **Traverse the composition tree** to find intermediate types
2. **Execute and capture** each step's output
3. **Return what user requests** via projection

### With Structure Preservation

```python
# If query = ComposedMorphism(left, right):
query = codes_for >> associated_with

# Can traverse:
query.left   # → codes_for (Gene → Protein)
query.right  # → associated_with (Protein → Disease)

# Can execute step-by-step:
proteins = query.left.execute(gene)
diseases = query.right.execute(proteins)

# Can return both:
return {'intermediate': proteins, 'output': diseases}
```

### Without Structure (Current)

```python
# query = RelationalMorphism(Gene → Disease)
# No .left or .right!
# Can only execute end-to-end
# Can't capture intermediates
```

**Conclusion**: Solving composition flattening also solves intermediate results!

---

## Solutions (Multiple Approaches)

### Solution 1: Quick Fix - `WithIntermediates()` Wrapper

**Pros**: Works with current code, no breaking changes
**Cons**: Limited flexibility, doesn't solve root cause

```python
class WithIntermediates(RelationalMorphism):
    """Captures intermediate results during execution."""

    @dataclass
    class Result:
        input: Any
        output: Any
        intermediates: List[Any]

    def execute_impl(self, data):
        # Execute composition, tracking intermediates
        # ...
        return Result(input=data, output=final, intermediates=[...])


# Usage
query = codes_for >> associated_with
wrapped = WithIntermediates(query)
result = wrapped.execute("BRCA1")

print(result.output)         # Final result
print(result.intermediates)  # Intermediate values
print(result.path)           # Full path
```

---

### Solution 2: `Project()` - Explicit Selection (SQL-like)

**Pros**: Explicit control, familiar SQL semantics
**Cons**: Verbose, needs to know what's available

```python
class Project(RelationalMorphism):
    """
    Select which outputs to return (like SQL SELECT).

    Examples:
        # Return just output (default)
        Project(query, outputs=['output'])

        # Return input and output
        Project(query, outputs=['input', 'output'])

        # Return everything
        Project(query, outputs=['input', 'intermediate', 'output'])
    """
    pass


# Usage
query = codes_for >> associated_with

# Get genes and diseases, skip proteins
projected = Project(query, outputs=['input', 'output'])
result = projected.execute("BRCA1")
# → {'input': "BRCA1", 'output': {"breast_cancer", ...}}
```

---

### Solution 3: `PathMorphism` - Return Full Path (Graph-like)

**Pros**: Natural for graph queries, simple
**Cons**: Returns everything (can't select)

```python
class PathMorphism(RelationalMorphism):
    """
    Returns the entire path through composition (like Neo4j path).

    Examples:
        path_query = PathMorphism(codes_for >> associated_with)
        path = path_query.execute("BRCA1")

        path[0]  # Input (Gene)
        path[1]  # Intermediate (Protein)
        path[2]  # Output (Disease)
    """
    pass


# Usage
query = codes_for >> associated_with
path_query = PathMorphism(query)
path = path_query.execute("BRCA1")

print(path.input)          # Gene
print(path.intermediates())# [Protein]
print(path.output)         # Disease
print(path[1])             # Access by index
```

---

### Solution 4: `MultiOutput` - Categorical Product (Mathematical)

**Pros**: Mathematically rigorous, composable
**Cons**: More complex, needs product types

```python
class MultiOutput(RelationalMorphism):
    """
    Multi-output morphism using categorical products.

    Returns a product (tuple) of selected values.
    Mathematically: f : A → B × C × D

    Examples:
        # Return (Gene, Disease) pairs
        multi = MultiOutput(query, capture=['input', 'output'])
        result = multi.execute(gene)
        # → (Gene("BRCA1"), {"breast_cancer", ...})
    """
    pass


# Usage
query = codes_for >> associated_with

# Return (Gene, Protein, Disease) triples
multi = MultiOutput(query, capture=['input', 'intermediate', 'output'])
result = multi.execute("BRCA1")
# → ("BRCA1", "BRCA1_protein", "breast_cancer")

# Can unpack
gene, protein, disease = result
```

---

### Solution 5: Category Theory Approach - Products & Projections

**This is the mathematically correct solution!**

In category theory, we need:

1. **Product**: `A ⊗ B` (combine types)
2. **Diagonal/Copy**: `Δ : A → A ⊗ A` (duplicate value)
3. **Projections**: `π₁ : A ⊗ B → A`, `π₂ : A ⊗ B → B` (select component)

```python
from quiver.monoidal import Tensor, Copy, Project

# Return both Gene and Disease
query = Copy(Gene) @ (codes_for >> associated_with)
# Type: Gene → (Gene ⊗ Disease)

# Execute
result = query.execute(gene)
# → (gene, disease)

# Or: Return Gene, Protein, Disease
query = (
    Copy(Gene) @           # Gene → (Gene ⊗ Gene)
    (Identity(Gene) @ codes_for) @  # (Gene ⊗ Gene) → (Gene ⊗ Protein)
    (Identity(Gene) @ Identity(Protein) @ associated_with)
    # → (Gene ⊗ Protein ⊗ Disease)
)
```

**This is what monoidal categories give you!**

---

### Solution 6: Execute with Return Specification (Pragmatic)

**Extend execute() method to accept return specification:**

```python
class RelationalMorphism:
    def execute(
        self,
        data,
        return_: Union[str, List[str]] = 'output',
        capture_intermediates: bool = False
    ):
        """
        Execute morphism with configurable return.

        Args:
            data: Input data
            return_: What to return:
                - 'output': Just final result (default)
                - 'all': Dict with input, intermediates, output
                - 'path': Path object with all values
                - ['input', 'output']: Specific selection
            capture_intermediates: If True, track intermediate values

        Returns:
            Depends on return_ parameter
        """
        if return_ == 'output' and not capture_intermediates:
            # Fast path - current behavior
            return self.execute_impl(data)

        else:
            # Slow path - capture intermediates
            # ... traverse composition and capture ...
```

**Usage**:
```python
query = codes_for >> associated_with

# Default behavior (backward compatible)
result = query.execute("BRCA1")
# → {"breast_cancer", ...}

# Return all
result = query.execute("BRCA1", return_='all')
# → {'input': ..., 'intermediate': ..., 'output': ...}

# Return path
result = query.execute("BRCA1", return_='path')
# → Path([Gene, Protein, Disease])

# Select specific
result = query.execute("BRCA1", return_=['input', 'output'])
# → {'input': Gene, 'output': Disease}
```

---

## Relationship to Backend Compilation

This is crucial for **SQL compilation** too!

### Neo4j Example

```cypher
MATCH p=(g:Gene)-[:CODES_FOR]->(p:Protein)-[:ASSOCIATED_WITH]->(d:Disease)
WHERE g.chromosome = "17"
RETURN g.id, p.name, d.prevalence
```

### SQL Equivalent (PostgreSQL)

```sql
SELECT
    g.id AS gene_id,
    p.name AS protein_name,
    d.prevalence AS disease_prevalence
FROM genes g
JOIN gene_protein gp ON g.id = gp.gene_id
JOIN proteins p ON gp.protein_id = p.id
JOIN protein_disease pd ON p.id = pd.protein_id
JOIN diseases d ON pd.disease_id = d.id
WHERE g.chromosome = '17'
```

**Note**: SQL naturally returns **all joined tables**! We SELECT which columns.

### In Quiver

```python
# Build query
query = gene_filter >> codes_for >> associated_with

# Compile to SQL with projection
sql = backend.compile(
    query,
    select=['gene.id', 'protein.name', 'disease.prevalence']
)

# Or use Project
projected = Project(
    query,
    outputs=['input', 'intermediate', 'output'],
    fields={
        'input': ['id'],
        'intermediate': ['name'],
        'output': ['prevalence']
    }
)
sql = backend.compile(projected)
```

**Key insight**: Backends need to know what to SELECT/RETURN!

---

## Recommended Implementation Strategy

### Phase 1: Quick Win - `WithIntermediates()`

1. Implement wrapper class (works with current code)
2. Add to `operations.py`
3. Write tests
4. Document with examples

**Timeline**: 1 day

### Phase 2: Extend `execute()` Method

1. Add `return_` parameter to `execute()`
2. Implement intermediate capture logic
3. Update all morphism subclasses
4. Add integration tests

**Timeline**: 3 days

### Phase 3: Proper Products (Long-term)

1. Implement categorical products (`A ⊗ B`)
2. Add `Copy` morphism (`A → A ⊗ A`)
3. Add projection morphisms (`π₁`, `π₂`)
4. Extend type system for product types
5. Update backends to compile products

**Timeline**: 2 weeks

**This requires the full cartesian bicategory structure!**

---

## Category Theory Background

### What You're Asking For: Cartesian Categories

A **cartesian category** has:

1. **Products**: For any A, B there exists A × B
2. **Projections**: π₁: A × B → A, π₂: A × B → B
3. **Universal property**: Any morphism to A × B factors through projections

**In Quiver**:
- Types: `Gene ⊗ Protein` (product type)
- Projections: `π₁: (Gene ⊗ Protein) → Gene`
- Composition: `(f: A → B, g: A → C) ⟹ (f ⊗ g): A → (B ⊗ C)`

### You Already Have: Monoidal Categories

Quiver already has **monoidal categories** (`traced/`):
- Tensor: `⊗` (already implemented!)
- Identity: `I` (unit object)
- Associators, unitors, etc.

**What's missing**: The **diagonal/copy morphism** `Δ: A → A ⊗ A`

In a **cartesian monoidal category**:
- Every object A has `Δ: A → A ⊗ A` (copy)
- Every object A has `!: A → I` (delete)

These make it **cartesian**!

### Why This Matters

```python
# With cartesian structure:
query = (
    Δ(Gene) >>                    # Copy gene: Gene → (Gene ⊗ Gene)
    (id(Gene) ⊗ codes_for) >>     # Keep gene, apply codes_for
    (id(Gene) ⊗ associated_with)  # → (Gene ⊗ Disease)
)

result = query.execute(gene)
# → (gene, disease)  # Both outputs!
```

**This is the mathematically correct way to return multiple values!**

---

## SQL Backend Integration

### Current SQL Compilation

```python
backend.compile(gene_filter >> codes_for >> associated_with)
# → SELECT d.* FROM genes g JOIN ... diseases d WHERE ...
```

### With Intermediate Results

```python
query = MultiOutput(
    gene_filter >> codes_for >> associated_with,
    capture=['input', 'intermediate', 'output']
)

backend.compile(query)
# → SELECT g.*, p.*, d.*
#   FROM genes g
#   JOIN gene_protein gp ON ...
#   JOIN proteins p ON ...
#   JOIN protein_disease pd ON ...
#   JOIN diseases d ON ...
#   WHERE g.chromosome = '17'
```

Or with projection:

```python
projected = Project(
    query,
    outputs=['input', 'output'],
    fields={'input': ['id', 'name'], 'output': ['prevalence']}
)

backend.compile(projected)
# → SELECT g.id, g.name, d.prevalence
#   FROM genes g
#   JOIN ...
#   WHERE ...
```

---

## Summary

### The Problem
- Current: Purely functional (A → B), intermediates discarded
- Need: Projectible results (return A, B, or both)
- Like: Neo4j's RETURN, SQL's SELECT

### Why It Matters
- Real queries need intermediate results
- Debugging requires inspection
- Efficiency (one query, multiple outputs)

### Solutions (Short to Long-term)

1. **Quick**: `WithIntermediates()` wrapper
2. **Pragmatic**: Extend `execute()` with `return_` parameter
3. **Structured**: Requires `ComposedMorphism` (composition structure preservation)
4. **Rigorous**: Implement cartesian monoidal category (products + diagonal)

### Recommendation

**Short-term**: Implement Solution 1 (WithIntermediates) + Solution 2 (extended execute)
- Works with current code
- Provides needed functionality
- Buys time for long-term solution

**Long-term**: Implement cartesian structure
- Add `Copy` morphism: `A → A ⊗ A`
- Add projections: `π₁`, `π₂`
- Extend type system for products
- Update backends

**This is connected to composition flattening!** Both are solved by preserving structure.

---

## Next Steps

1. Review prototype code in `examples/experimental/intermediate_results_prototype.py`
2. Choose approach (recommend: WithIntermediates + extended execute)
3. Implement chosen solution
4. Add tests
5. Update documentation
6. Plan long-term cartesian category implementation

---

**Your insight is spot-on**: We need a RETURN statement. And it's deeply connected to the mathematical structure we're building!
