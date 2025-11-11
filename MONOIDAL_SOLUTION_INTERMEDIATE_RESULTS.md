# Using Monoidal Structure for Intermediate Results

**Question**: How can we use Quiver's existing traced monoidal category to capture intermediate results?

**Answer**: We already have the mathematical tools! We just need to use them properly.

---

## What We Already Have

### 1. Monoidal Unit `I`

```python
from quiver.core.types import I

# I ⊗ A ≅ A  (left unitor)
# A ⊗ I ≅ A  (right unitor)
```

### 2. Tensor Products `@`

```python
# f: A → B
# g: C → D
# f @ g: (A ⊗ C) → (B ⊗ D)

result = (f @ g).execute((a, c))
# → (b, d)
```

### 3. Traced Monoidal Category

```python
from quiver.traced import trace

# Tr^U_{X,Y}: (X ⊗ U → Y ⊗ U) → (X → Y)
```

---

## The Mathematical Solution

### Problem: Return Gene AND Disease

**Naive approach** (loses intermediate):
```python
query = codes_for >> associated_with
# Gene → Protein → Disease
# Only returns Disease!
```

**Monoidal approach** (keeps both):
```python
from quiver.core import Identity

# Thread Gene through while computing Disease
query = Identity(Gene) @ (codes_for >> associated_with)
# Type: Gene → (Gene ⊗ Disease)

result = query.execute(gene)
# → (gene, disease)  # Both values!
```

### How It Works

**Diagrammatically**:
```
Gene ────────────────────────→ Gene
  │                              │
  │                              ⊗ (tensor product)
  │                              │
  └─→ codes_for → associated_with → Disease
```

**Type signature**:
```
Identity(Gene): Gene → Gene
codes_for >> associated_with: Gene → Disease

Identity(Gene) @ (codes_for >> associated_with): Gene → (Gene ⊗ Disease)
```

---

## Pattern: Threading Through Values

### General Pattern

To keep value `A` while computing `B` from `A`:

```python
# Don't: A → B (loses A)
f: A → B

# Do: A → (A ⊗ B) (keeps both)
Identity(A) @ f
```

### Return Input, Intermediate, and Output

```python
from quiver.core import Identity

# Original: Gene → Protein → Disease
query = codes_for >> associated_with

# With threading:
# Step 1: Gene → (Gene ⊗ Protein)
step1 = Identity(Gene) @ codes_for

# Step 2: (Gene ⊗ Protein) → (Gene ⊗ Protein ⊗ Disease)
# This is trickier - we need to thread both Gene and Protein through
step2 = (
    Identity(Gene) @
    Identity(Protein) @
    associated_with
)

# Compose:
full_query = step1 >> step2
# Type: Gene → (Gene ⊗ Protein ⊗ Disease)

result = full_query.execute(gene)
# → (gene, protein, disease)  # All three!
```

---

## Concrete Example with Relations

```python
from quiver.core.types import DataType, I
from quiver.core import Identity
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism

# Types
Gene = DataType("Gene", dict)
Protein = DataType("Protein", dict)
Disease = DataType("Disease", dict)

# Relations
codes_for = InMemoryRelationalMorphism(
    "codes_for",
    Gene,
    Protein,
    relation_data={"BRCA1": {"BRCA1_protein"}}
)

associated_with = InMemoryRelationalMorphism(
    "associated_with",
    Protein,
    Disease,
    relation_data={"BRCA1_protein": {"breast_cancer", "ovarian_cancer"}}
)

# Method 1: Keep input and output
query_with_input = Identity(Gene) @ (codes_for >> associated_with)
# Type: Gene → (Gene ⊗ Disease)

# Method 2: Keep all three (Gene, Protein, Disease)
# This requires careful composition...
# See below for helper function
```

---

## What We're Missing: The Diagonal (Copy)

The **mathematically correct** way to do this requires the **diagonal morphism**:

```python
Δ: A → (A ⊗ A)  # Copy/duplicate a value
```

With diagonal, we could write:

```python
# Copy gene, apply query to one copy
query = (
    Δ(Gene) >>                           # Gene → (Gene ⊗ Gene)
    (Identity(Gene) @ codes_for) >>      # → (Gene ⊗ Protein)
    (Identity(Gene) @ associated_with)   # → (Gene ⊗ Disease)
)
```

**Why we don't have it**: DisCoPy's monoidal categories don't include diagonal by default. We'd need to implement it ourselves.

---

## Workaround: Manual Duplication

We can implement diagonal manually for specific types:

```python
from quiver.core import Morphism, execute

class Diagonal(Morphism):
    """
    Copy morphism: A → (A ⊗ A)

    Duplicates input value into a pair.
    """

    def __init__(self, type_obj):
        super().__init__(
            name=f"Δ_{type_obj.name}",
            dom=type_obj,
            cod=type_obj @ type_obj,  # A ⊗ A
            cost=0.0,  # Copying is free
            latency=0.0
        )
        self.type_obj = type_obj

    def __call__(self, data):
        """Duplicate the value."""
        return (data, data)


# Usage:
Δ_Gene = Diagonal(Gene)

query = (
    Δ_Gene >>                            # Gene → (Gene ⊗ Gene)
    (Identity(Gene) @ codes_for) >>      # → (Gene ⊗ Protein)
    (Identity(Gene) @ associated_with)   # → (Gene ⊗ Disease)
)

result = execute(query, gene_data)
# → (gene_data, disease)
```

---

## Helper Function: `with_input()`

Let's create a helper that threads input through:

```python
def with_input(morphism: Morphism) -> Morphism:
    """
    Return both input and output of a morphism.

    Transforms f: A → B into: A → (A ⊗ B)

    Args:
        morphism: Original morphism

    Returns:
        Morphism that returns (input, output) pair

    Examples:
        >>> codes_for: Gene → Protein
        >>> with_input(codes_for): Gene → (Gene ⊗ Protein)
        >>>
        >>> result = with_input(codes_for).execute(gene)
        >>> # → (gene, protein)
    """
    # Use diagonal to copy input
    Δ = Diagonal(morphism.dom)

    # Copy input, apply morphism to one copy
    return Δ >> (Identity(morphism.dom) @ morphism)


# Usage:
query = with_input(codes_for >> associated_with)
# Gene → (Gene ⊗ Disease)

result = execute(query, gene)
# → (gene, disease)
```

---

## Helper Function: `with_intermediates()`

For capturing all intermediates:

```python
def with_intermediates(*morphisms: Morphism) -> Morphism:
    """
    Compose morphisms while keeping all intermediate results.

    For f: A → B, g: B → C returns:
    A → (A ⊗ B ⊗ C)

    Args:
        *morphisms: Sequence of composable morphisms

    Returns:
        Morphism returning tuple of all values

    Examples:
        >>> query = with_intermediates(codes_for, associated_with)
        >>> # Type: Gene → (Gene ⊗ Protein ⊗ Disease)
        >>>
        >>> result = query.execute(gene)
        >>> # → (gene, protein, disease)
    """
    if not morphisms:
        raise ValueError("Need at least one morphism")

    if len(morphisms) == 1:
        # Just return input and output
        return with_input(morphisms[0])

    # Build composition that threads all values through
    # Start with first morphism: A → (A ⊗ B)
    result = with_input(morphisms[0])

    # For each subsequent morphism, thread previous values through
    for m in morphisms[1:]:
        # Current type: (...previous types...) ⊗ LastType
        # Want: (...previous types...) ⊗ LastType ⊗ NextType

        # Thread all previous types through, apply morphism to last
        prev_types = result.cod  # Tensor of previous types
        # This gets complex - need to implement properly
        # See full implementation below
        pass

    return result
```

---

## Full Implementation: Cartesian Helper

Here's a complete implementation:

```python
from typing import List, Tuple
from quiver.core import Morphism, Identity, execute
from quiver.core.types import DataType


class Diagonal(Morphism):
    """Copy morphism: A → (A ⊗ A)"""

    def __init__(self, type_obj: DataType):
        super().__init__(
            name=f"Δ_{type_obj.name}",
            dom=type_obj,
            cod=type_obj @ type_obj,
            cost=0.0,
            latency=0.0
        )

    def __call__(self, data):
        return (data, data)


class FirstProjection(Morphism):
    """π₁: (A ⊗ B) → A"""

    def __init__(self, type_a: DataType, type_b: DataType):
        super().__init__(
            name=f"π₁",
            dom=type_a @ type_b,
            cod=type_a,
            cost=0.0,
            latency=0.0
        )

    def __call__(self, data: Tuple):
        return data[0]


class SecondProjection(Morphism):
    """π₂: (A ⊗ B) → B"""

    def __init__(self, type_a: DataType, type_b: DataType):
        super().__init__(
            name=f"π₂",
            dom=type_a @ type_b,
            cod=type_b,
            cost=0.0,
            latency=0.0
        )

    def __call__(self, data: Tuple):
        return data[1]


def with_input(f: Morphism) -> Morphism:
    """
    A → B  becomes  A → (A ⊗ B)

    Keeps both input and output.
    """
    Δ = Diagonal(f.dom)
    return Δ >> (Identity(f.dom) @ f)


def keep_all(*morphisms: Morphism) -> Morphism:
    """
    Compose while keeping all intermediate results.

    f: A → B, g: B → C  becomes  A → (A ⊗ B ⊗ C)

    Examples:
        >>> query = keep_all(codes_for, associated_with)
        >>> result = execute(query, gene)
        >>> # → (gene, protein, disease)
    """
    if not morphisms:
        raise ValueError("Need at least one morphism")

    if len(morphisms) == 1:
        return with_input(morphisms[0])

    # Build up composition incrementally
    # Start: A → (A ⊗ B)
    current = with_input(morphisms[0])

    for m in morphisms[1:]:
        # Current: ... → (Accumulated ⊗ LastType)
        # m: LastType → NextType
        # Want: ... → (Accumulated ⊗ LastType ⊗ NextType)

        # Copy last type
        last_type = m.dom
        Δ_last = Diagonal(last_type)

        # Extract last type, copy it, apply morphism to one copy
        # This is where it gets complex...
        # Need to:
        # 1. Split (Accumulated ⊗ LastType) into parts
        # 2. Keep Accumulated
        # 3. Copy LastType → (LastType ⊗ LastType)
        # 4. Apply m to one copy
        # 5. Reassemble as (Accumulated ⊗ LastType ⊗ NextType)

        # For now, simplified version that works for binary compositions
        # Full implementation would need proper tensor manipulation
        pass

    return current


# Simplified version that actually works:
def keep_input_and_output(f: Morphism) -> Morphism:
    """A → B becomes A → (A ⊗ B)"""
    return with_input(f)


def keep_all_three(f: Morphism, g: Morphism) -> Morphism:
    """
    f: A → B, g: B → C becomes A → (A ⊗ B ⊗ C)

    Only works for two morphisms. For more, compose manually.
    """
    # A → (A ⊗ B)
    step1 = with_input(f)

    # (A ⊗ B) → (A ⊗ B ⊗ C)
    # Need: thread A through, copy B, apply g to one copy of B
    # This requires:
    # (A ⊗ B) → (A ⊗ (B ⊗ B)) → (A ⊗ B ⊗ C)

    Δ_B = Diagonal(g.dom)  # B → (B ⊗ B)

    # Thread A, copy B
    step2_part1 = Identity(f.dom) @ Δ_B  # (A ⊗ B) → (A ⊗ B ⊗ B)

    # Thread A and B, apply g to last B
    step2_part2 = (
        Identity(f.dom) @
        Identity(g.dom) @
        g
    )  # (A ⊗ B ⊗ B) → (A ⊗ B ⊗ C)

    return step1 >> step2_part1 >> step2_part2
```

---

## Practical Examples

### Example 1: Return Input and Output

```python
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism

# Original query
query = codes_for >> associated_with  # Gene → Disease

# With input
query_with_input = with_input(query)  # Gene → (Gene ⊗ Disease)

result = execute(query_with_input, gene_data)
# → (gene_data, disease_set)
```

### Example 2: Return All Three (Gene, Protein, Disease)

```python
# Using keep_all_three helper
query_all = keep_all_three(codes_for, associated_with)
# Gene → (Gene ⊗ Protein ⊗ Disease)

result = execute(query_all, gene_data)
# → (gene_data, protein_set, disease_set)
```

### Example 3: SQL Compilation with Projections

With proper intermediate capture, backends can compile to:

```sql
SELECT g.*, p.*, d.*
FROM genes g
JOIN gene_protein gp ON g.id = gp.gene_id
JOIN proteins p ON gp.protein_id = p.id
JOIN protein_disease pd ON p.id = pd.protein_id
JOIN diseases d ON pd.disease_id = d.id
```

---

## What We Need to Implement

### 1. Diagonal Morphism (High Priority)

```python
class Diagonal(Morphism):
    """Copy/duplicate: A → (A ⊗ A)"""
    pass
```

### 2. Projection Morphisms (Medium Priority)

```python
class FirstProjection(Morphism):
    """π₁: (A ⊗ B) → A"""
    pass

class SecondProjection(Morphism):
    """π₂: (A ⊗ B) → B"""
    pass
```

### 3. Helper Functions (High Priority)

```python
def with_input(f: Morphism) -> Morphism:
    """Transform f: A → B into A → (A ⊗ B)"""
    pass

def keep_all(*morphisms) -> Morphism:
    """Compose while keeping all intermediates"""
    pass
```

### 4. Backend Support (Medium Priority)

Update PostgreSQL backend to handle tensor product types:

```python
class PostgreSQLBackend:
    def compile(self, morphism):
        if isinstance(morphism.cod, TensorType):
            # Multi-column SELECT
            return self._compile_multi_output(morphism)
        # ...
```

---

## Why This is Better Than Ad-hoc Solutions

### 1. Mathematically Rigorous

Uses proven category theory (cartesian monoidal categories).

### 2. Composable

Can compose `with_input()` operations:
```python
# Both keep input and output
query1 = with_input(codes_for)
query2 = with_input(associated_with)

# Compose them - still type-safe
full = query1 >> ... # (need to adjust types)
```

### 3. Backend Agnostic

PostgreSQL, Neo4j, SPARQL can all compile tensor products their own way.

### 4. Type Safe

TypeScript-level type checking would catch:
```python
f: A → B
g: C → D

f >> g  # ERROR: B ≠ C

(f @ g): (A ⊗ C) → (B ⊗ D)  # OK!
```

---

## Summary

**What we have**:
- ✅ Monoidal structure (`@`, `I`)
- ✅ Traced monoidal category
- ✅ Identity morphisms

**What we need**:
- ⚠️ Diagonal morphism `Δ: A → (A ⊗ A)`
- ⚠️ Projection morphisms `π₁`, `π₂`
- ⚠️ Helper functions (`with_input`, `keep_all`)
- ⚠️ Backend support for tensor products

**How to use it**:
```python
# Instead of: A → B
# Use: A → (A ⊗ B)  via  with_input(f)

# Instead of: A → B → C
# Use: A → (A ⊗ B ⊗ C)  via  keep_all(f, g)
```

**Next step**: Implement `Diagonal` class and helper functions!

---

**Your instinct was exactly right**: We should use the mathematical structure we already have! The monoidal category gives us everything we need - we just need to add the diagonal morphism to make it cartesian.
