# Bicategory Operations: Python Syntax Guide

**A complete reference for writing bicategory of relations queries in Quiver**

---

## Current Operations (Already Implemented)

### 1. Sequential Composition: `>>`

**Mathematical notation**: R ; S  or  R ∘ S

**Python syntax**:
```python
from quiver.experimental.relations import InMemoryRelationalMorphism

# Define relations
codes_for = InMemoryRelationalMorphism("codes_for", Gene, Protein)
associated_with = InMemoryRelationalMorphism("associated_with", Protein, Disease)

# Compose sequentially
gene_to_disease = codes_for >> associated_with

# Execution: Gene → Protein → Disease
result = gene_to_disease.execute("BRCA1")
```

**Properties**:
- Associative: `(R >> S) >> T == R >> (S >> T)`
- Has identity: `id_A >> R == R == R >> id_B`

---

### 2. Parallel Composition (Tensor): `@`

**Mathematical notation**: R ⊗ S

**Python syntax**:
```python
# Two independent relations
treats = InMemoryRelationalMorphism("treats", Drug, Disease)
regulates = InMemoryRelationalMorphism("regulates", Gene, Process)

# Parallel composition (from monoidal category)
parallel = treats @ regulates

# Type: (Drug ⊗ Gene) → (Disease ⊗ Process)
# Executes both independently
result = parallel.execute((drug_data, gene_data))
```

**Properties**:
- Symmetric monoidal: `R @ S ≅ S @ R` (with symmetry isomorphism)
- Associative: `(R @ S) @ T ≅ R @ (S @ T)`
- Unit: `I @ R ≅ R ≅ R @ I`

---

### 3. Reverse (Converse): `.reverse()`

**Mathematical notation**: R⁻¹  or  R†  or  R°

**Python syntax** (three equivalent ways):
```python
# Forward relation
treats = InMemoryRelationalMorphism("treats", Drug, Disease)

# Method 1: .reverse() - RECOMMENDED
treated_by = treats.reverse()

# Method 2: ~ operator - CONCISE
treated_by = ~treats

# Method 3: .dagger() - MATHEMATICAL (alias)
treated_by = treats.dagger()

# Type: Disease → Drug (reversed!)
diseases_for_drug = treats.execute("olaparib")
drugs_for_disease = treated_by.execute("breast_cancer")
```

**Properties**:
- Involution: `R.reverse().reverse() == R`
- Contravariant: `(R >> S).reverse() == S.reverse() >> R.reverse()`
- Identity: `identity.reverse() == identity`

**When to use each syntax**:
- `.reverse()` - Most readable, recommended for production code and teaching
- `~` operator - Very concise, great for complex compositions
- `.dagger()` - For academic papers and mathematical precision

---

## Additional Operations (Now Implemented)

### 4. Intersection: `&`

**Mathematical notation**: R ∩ S

**Proposed Python syntax**:
```python
# Two relations with same type signature
protein_disease_1 = InMemoryRelationalMorphism("from_source_1", Protein, Disease)
protein_disease_2 = InMemoryRelationalMorphism("from_source_2", Protein, Disease)

# Intersection: only edges that appear in BOTH relations
consensus = protein_disease_1 & protein_disease_2

# Execution: Returns diseases that appear in both databases
result = consensus.execute("BRCA1_protein")
```

**Semantics**:
- `(R ∩ S)(x, y)` iff `R(x, y)` AND `S(x, y)`
- For sets: `{(a,b) | (a,b) ∈ R and (a,b) ∈ S}`

**Properties**:
- Commutative: `R & S == S & R`
- Associative: `(R & S) & T == R & (S & T)`
- Identity: `R & top == R` (where `top` is the full relation)
- Zero: `R & bottom == bottom` (where `bottom` is the empty relation)

**Implementation**:
```python
def __and__(self, other: RelationalMorphism) -> RelationalMorphism:
    """Intersection of two relations (R ∩ S)."""
    if not (self.dom == other.dom and self.cod == other.cod):
        raise TypeError("Can only intersect relations with same domain/codomain")

    return IntersectionMorphism(self, other)
```

---

### 5. Union: `|`

**Mathematical notation**: R ∪ S

**Proposed Python syntax**:
```python
# Combine evidence from multiple sources
manual_curation = InMemoryRelationalMorphism("manual", Gene, Disease)
text_mining = InMemoryRelationalMorphism("mined", Gene, Disease)

# Union: edges from EITHER relation
combined = manual_curation | text_mining

# Execution: Returns diseases from both sources
result = combined.execute("BRCA1")
```

**Semantics**:
- `(R ∪ S)(x, y)` iff `R(x, y)` OR `S(x, y)`
- For sets: `{(a,b) | (a,b) ∈ R or (a,b) ∈ S}`

**Properties**:
- Commutative: `R | S == S | R`
- Associative: `(R | S) | T == R | (S | T)`
- Identity: `R | bottom == R`
- Absorption: `R | top == top`

**Implementation**:
```python
def __or__(self, other: RelationalMorphism) -> RelationalMorphism:
    """Union of two relations (R ∪ S)."""
    if not (self.dom == other.dom and self.cod == other.cod):
        raise TypeError("Can only union relations with same domain/codomain")

    return UnionMorphism(self, other)
```

---

### 6. Identity Relation: `Identity(type)`

**Mathematical notation**: id_A  or  1_A

**Proposed Python syntax**:
```python
from quiver.experimental.relations import Identity

# Identity relation on Gene type
id_gene = Identity(Gene)

# Properties:
# - id_gene >> R == R (left identity)
# - R >> id_gene == R (right identity)
# - id_gene.reverse() == id_gene (self-adjoint)

# Execution: Returns the same element
result = id_gene.execute("BRCA1")  # Returns "BRCA1"
```

**Implementation**:
```python
class Identity(RelationalMorphism):
    """Identity relation on a type."""

    def __init__(self, type_obj):
        super().__init__(
            name=f"id_{type_obj.name}",
            dom=type_obj,
            cod=type_obj,
            cardinality=Cardinality.ONE_TO_ONE,
            relation_type=RelationType.FUNCTIONAL
        )

    def execute_impl(self, data):
        return data  # Identity just returns input
```

---

### 7. Filter (Subidentity)

**Mathematical notation**: F ⊆ id_A  (filters are predicates)

**Python syntax**:
```python
from quiver.experimental.relations import Filter

# Filter: only genes on chromosome 17
chr17_filter = Filter(
    Gene,
    predicate=lambda g: g.get("chromosome") == "17"
)

# Compose with other relations
brca_pathway = chr17_filter >> codes_for >> associated_with

# Or use as intersection with identity
filtered_relation = codes_for & (chr17_filter @ Identity(Protein))
```

**Properties**:
- `F ⊆ id` (subset of identity)
- `F >> F == F` (idempotent)
- Modular law: `(R >> S) & F ⊆ R >> (S & (R.reverse() >> F))`

---

### 8. Meet and Join Operations

**Meet (greatest lower bound)**: `R.meet(S)` or `R ∧ S`

**Join (least upper bound)**: `R.join(S)` or `R ∨ S`

**Proposed Python syntax**:
```python
# In allegory structure, these are the lattice operations
lower_bound = R.meet(S)  # Largest relation contained in both
upper_bound = R.join(S)  # Smallest relation containing both

# For relations as sets:
# meet = intersection (R ∩ S)
# join = union (R ∪ S)
```

---

## Complete Example: All Operations Together

```python
from quiver.experimental.relations import (
    InMemoryRelationalMorphism,
    Identity,
    Thinning
)

# ============================================================================
# Define basic relations
# ============================================================================

codes_for = InMemoryRelationalMorphism("codes_for", Gene, Protein)
associated_with = InMemoryRelationalMorphism("associated_with", Protein, Disease)
treats = InMemoryRelationalMorphism("treats", Drug, Disease)

# ============================================================================
# Sequential composition: >>
# ============================================================================

gene_to_disease = codes_for >> associated_with
# Type: Gene → Disease
# Semantic: Which diseases is this gene associated with?

# ============================================================================
# Reverse (converse): .reverse()
# ============================================================================

disease_to_drug = treats.reverse()  # or ~treats
# Type: Disease → Drug (reversed from Drug → Disease)
# Semantic: Which drugs treat this disease?

# ============================================================================
# Composed with reverse
# ============================================================================

gene_to_drug = gene_to_disease >> disease_to_drug
# Type: Gene → Drug
# Semantic: Gene → Protein → Disease → Drug (drug repositioning!)

# ============================================================================
# Parallel composition: @
# ============================================================================

from quiver.experimental.relations.frobenius import FrobeniusStructure

delta_gene = FrobeniusStructure.diagonal(Gene)  # Gene → Gene ⊗ Gene
# Type: Gene → (Gene, Gene)
# Semantic: Copy a gene value

# ============================================================================
# Intersection: & (to be implemented)
# ============================================================================

high_confidence = manual_annotation & computational_prediction
# Type: Protein → Disease
# Semantic: Only protein-disease links found by BOTH methods

# ============================================================================
# Union: | (to be implemented)
# ============================================================================

all_evidence = manual_annotation | computational_prediction | literature_mining
# Type: Protein → Disease
# Semantic: Protein-disease links from ANY source

# ============================================================================
# Identity: Identity(Type)
# ============================================================================

id_gene = Identity(Gene)
assert codes_for >> id_protein == codes_for  # Right identity
assert id_gene >> codes_for == codes_for      # Left identity

# ============================================================================
# Thinning (filter): Thinning(Type, predicate)
# ============================================================================

tumor_suppressors = Thinning(Gene, lambda g: g["function"] == "tumor suppressor")
cancer_genes = tumor_suppressors >> codes_for >> associated_with
# Type: Gene → Disease (but filtered to only tumor suppressor genes)

# ============================================================================
# Complex query using all operations
# ============================================================================

# Find drugs for diseases linked to tumor suppressor genes on chr17
precision_medicine_query = (
    Filter(Gene, lambda g: g["chromosome"] == "17") >>  # Filter
    Filter(Gene, lambda g: "tumor suppressor" in g["function"]) >>  # Filter
    codes_for >>                                          # Compose
    associated_with >>                                    # Compose
    treats.reverse()                                      # Reverse
)

# With intersection for high confidence
high_confidence_query = (
    (manual_curated & computational_predicted) >>  # Intersection
    treats.reverse()
)

# With union for comprehensive search
comprehensive_query = (
    (source1 | source2 | source3) >>  # Union
    codes_for >>
    associated_with
)
```

---

## Algebraic Laws (Optimization Opportunities)

### Modular Law
```python
# Original query
query = (R >> S) & T

# Optimized (push filter earlier)
optimized = R >> (S & (R.reverse() >> T))
```

### Frobenius Laws
```python
# Original: Self-join then filter
query = R >> R.reverse() >> R

# Optimized: Just R (Frobenius equation)
optimized = R
```

### Filter Pushdown
```python
# Original: Filter after composition
query = (R >> S) & filter_on_target

# Optimized: Derive filter on source
source_filter = R.reverse() >> filter_on_target
optimized = (R & (source_filter >> Identity(B))) >> S
```

---

## Comparison with Other Notations

| Operation | Mathematical | DisCoPy | Quiver | SQL Analog |
|-----------|-------------|---------|--------|------------|
| Compose | R ; S | R >> S | R >> S | JOIN |
| Tensor | R ⊗ S | R @ S | R @ S | CROSS JOIN |
| Converse | R† | R[::-1] | R.reverse() or ~R | - |
| Intersect | R ∩ S | - | R & S | INTERSECT |
| Union | R ∪ S | - | R \| S | UNION |
| Identity | id_A | Id(A) | Identity(A) | - |
| Filter | F ⊆ id | - | Filter(...) | WHERE |

---

## Implementation Status

**✅ Fully Implemented**:
- ✅ `>>` (sequential composition)
- ✅ `@` (parallel composition / tensor)
- ✅ `.reverse()` (converse) - primary method
- ✅ `~` operator (converse) - concise shorthand
- ✅ `.dagger()` (converse) - mathematical alias
- ✅ `&` (intersection)
- ✅ `|` (union)
- ✅ `Identity(Type)` - identity relations
- ✅ `Filter(Type, predicate)` - subidentity relations

**Can add later**:
- `.meet()` and `.join()` as explicit lattice operations
- More advanced allegory operations
- Additional optimization rules

---

## Next Steps

1. Implement `__and__` for intersection
2. Implement `__or__` for union
3. Add `Identity` class
4. Add `Thinning` class for filters
5. Add tests for all operations
6. Update optimizer to use these operations

This gives us the complete bicategory of relations algebra in Python!
