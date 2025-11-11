"""
Cartesian Monoidal Category: Using Math to Capture Intermediate Results

This demonstrates how to use Quiver's existing monoidal structure
with a few additions (Diagonal, Projections) to solve the intermediate
results problem mathematically.
"""

from quiver.core import Morphism, execute
from quiver.core.types import DataType, I
from quiver.core.morphism import identity as Identity


# ============================================================================
# Cartesian Structure: The Missing Pieces
# ============================================================================

class Diagonal(Morphism):
    """
    Diagonal (Copy) morphism: Δ_A: A → (A ⊗ A)

    Duplicates a value into a pair. This is what makes a monoidal
    category into a CARTESIAN monoidal category.

    Mathematical properties:
    - Natural: (f ⊗ f) ∘ Δ_A = Δ_B ∘ f
    - Coassociative: (Δ ⊗ id) ∘ Δ = (id ⊗ Δ) ∘ Δ
    - Cocommutative: σ ∘ Δ = Δ (where σ is swap)

    Examples:
        >>> Δ = Diagonal(Gene)
        >>> result = Δ("BRCA1")
        >>> # → ("BRCA1", "BRCA1")
    """

    def __init__(self, type_obj: DataType):
        super().__init__(
            name=f"Δ_{type_obj.name}",
            dom=type_obj,
            cod=type_obj @ type_obj,  # A ⊗ A
            cost=0.0,  # Copying is free (semantically)
            latency=0.0
        )
        self._type = type_obj

    def execute_impl(self, data):
        """Duplicate the value."""
        return (data, data)

    def __call__(self, data):
        return self.execute_impl(data)


class FirstProjection(Morphism):
    """
    First projection: π₁: (A ⊗ B) → A

    Extracts first component of a tensor product.

    Examples:
        >>> π₁ = FirstProjection(Gene, Protein)
        >>> result = π₁((gene, protein))
        >>> # → gene
    """

    def __init__(self, type_a: DataType, type_b: DataType):
        super().__init__(
            name=f"π₁_{type_a.name},{type_b.name}",
            dom=type_a @ type_b,
            cod=type_a,
            cost=0.0,
            latency=0.0
        )
        self._type_a = type_a
        self._type_b = type_b

    def execute_impl(self, data):
        """Extract first component."""
        if isinstance(data, tuple) and len(data) >= 2:
            return data[0]
        raise ValueError(f"Expected tuple with 2+ elements, got {data}")

    def __call__(self, data):
        return self.execute_impl(data)


class SecondProjection(Morphism):
    """
    Second projection: π₂: (A ⊗ B) → B

    Extracts second component of a tensor product.

    Examples:
        >>> π₂ = SecondProjection(Gene, Protein)
        >>> result = π₂((gene, protein))
        >>> # → protein
    """

    def __init__(self, type_a: DataType, type_b: DataType):
        super().__init__(
            name=f"π₂_{type_a.name},{type_b.name}",
            dom=type_a @ type_b,
            cod=type_b,
            cost=0.0,
            latency=0.0
        )
        self._type_a = type_a
        self._type_b = type_b

    def execute_impl(self, data):
        """Extract second component."""
        if isinstance(data, tuple) and len(data) >= 2:
            return data[1]
        raise ValueError(f"Expected tuple with 2+ elements, got {data}")

    def __call__(self, data):
        return self.execute_impl(data)


# ============================================================================
# Helper Functions: High-Level API
# ============================================================================

def with_input(f: Morphism) -> Morphism:
    """
    Transform f: A → B into morphism A → (A ⊗ B).

    Returns both the input and output of f.

    Args:
        f: Morphism to wrap

    Returns:
        Morphism that returns (input, output) pair

    Examples:
        >>> codes_for: Gene → Protein
        >>> with_both = with_input(codes_for)
        >>> # Type: Gene → (Gene ⊗ Protein)
        >>>
        >>> result = execute(with_both, gene)
        >>> # → (gene, protein)
    """
    Δ = Diagonal(f.dom)
    return Δ >> (Identity(f.dom) @ f)


def keep_first_and_last(f: Morphism, g: Morphism) -> Morphism:
    """
    Compose f: A → B and g: B → C, returning (A ⊗ C).

    Skips intermediate B.

    Args:
        f: First morphism
        g: Second morphism (must compose with f)

    Returns:
        Morphism A → (A ⊗ C)

    Examples:
        >>> # codes_for: Gene → Protein
        >>> # associated_with: Protein → Disease
        >>> query = keep_first_and_last(codes_for, associated_with)
        >>> # Type: Gene → (Gene ⊗ Disease)
        >>>
        >>> result = execute(query, gene)
        >>> # → (gene, disease)  # No protein!
    """
    # Copy input
    Δ = Diagonal(f.dom)

    # Thread input through while composing f and g
    return Δ >> (Identity(f.dom) @ (f >> g))


def keep_all_three(f: Morphism, g: Morphism) -> Morphism:
    """
    Compose f: A → B and g: B → C, returning (A ⊗ B ⊗ C).

    Keeps all three values: input, intermediate, and output.

    Args:
        f: First morphism
        g: Second morphism

    Returns:
        Morphism A → (A ⊗ B ⊗ C)

    Examples:
        >>> query = keep_all_three(codes_for, associated_with)
        >>> # Type: Gene → (Gene ⊗ Protein ⊗ Disease)
        >>>
        >>> result = execute(query, gene)
        >>> # → (gene, protein, disease)
    """
    # Step 1: A → (A ⊗ B)
    step1 = with_input(f)

    # Step 2: (A ⊗ B) → (A ⊗ B ⊗ C)
    # Need to: keep A, copy B, apply g to one copy of B

    Δ_B = Diagonal(g.dom)  # B → (B ⊗ B)

    # Thread A through, copy B
    copy_b = Identity(f.dom) @ Δ_B  # (A ⊗ B) → (A ⊗ B ⊗ B)

    # Thread A and first B through, apply g to second B
    apply_g = (
        Identity(f.dom) @
        Identity(g.dom) @
        g
    )  # (A ⊗ B ⊗ B) → (A ⊗ B ⊗ C)

    return step1 >> copy_b >> apply_g


def select_outputs(morphism: Morphism, *indices: int) -> Morphism:
    """
    Select specific outputs from a multi-output morphism.

    Args:
        morphism: Morphism with tensor product codomain
        *indices: Indices to select (0-based)

    Returns:
        Morphism with selected outputs

    Examples:
        >>> query = keep_all_three(codes_for, associated_with)
        >>> # Returns: (Gene ⊗ Protein ⊗ Disease)
        >>>
        >>> # Select just Gene and Disease (skip Protein)
        >>> selected = select_outputs(query, 0, 2)
        >>> result = execute(selected, gene)
        >>> # → (gene, disease)
    """
    # For now, simplified implementation
    # Full implementation would need to properly manipulate tensor products
    class SelectionMorphism(Morphism):
        def __init__(self, inner, indices):
            super().__init__(
                name=f"select{indices}({inner.name})",
                dom=inner.dom,
                cod=inner.cod,  # Simplified
                cost=inner.cost,
                latency=inner.latency
            )
            self.inner = inner
            self.indices = indices

        def __call__(self, data):
            result = self.inner(data)
            if isinstance(result, tuple):
                return tuple(result[i] for i in self.indices)
            return result

    return SelectionMorphism(morphism, indices)


# ============================================================================
# Demonstration
# ============================================================================

if __name__ == "__main__":
    print("=" * 80)
    print("CARTESIAN MONOIDAL CATEGORY: Mathematical Intermediate Results")
    print("=" * 80)

    # Setup types
    Gene = DataType("Gene", str)
    Protein = DataType("Protein", str)
    Disease = DataType("Disease", str)

    # Simple test morphisms (not relations, just for demonstration)
    class AppendSuffix(Morphism):
        def __init__(self, name, dom, cod, suffix):
            super().__init__(name, dom, cod)
            self.suffix = suffix

        def execute_impl(self, data):
            return f"{data}_{self.suffix}"

        def __call__(self, data):
            return self.execute_impl(data)

    codes_for = AppendSuffix("codes_for", Gene, Protein, "protein")
    associated_with = AppendSuffix("associated_with", Protein, Disease, "disease")

    # Test data
    gene = "BRCA1"

    print("\n" + "=" * 80)
    print("Example 1: Diagonal (Copy)")
    print("=" * 80)

    Δ_Gene = Diagonal(Gene)
    print(f"\nMorphism: {Δ_Gene.name}")
    print(f"Type: {Δ_Gene.dom.name} → ({Δ_Gene.cod.name})")

    result = execute(Δ_Gene, gene)
    print(f"\nInput: {gene}")
    print(f"Output: {result}")
    print("✓ Value duplicated into pair")

    print("\n" + "=" * 80)
    print("Example 2: with_input() - Keep Input and Output")
    print("=" * 80)

    query = codes_for >> associated_with
    print(f"\nOriginal query: {getattr(query, 'name', str(query))}")
    print(f"Type: {query.dom.name} → {query.cod.name}")

    result_original = execute(query, gene)
    print(f"\nOriginal result: {result_original}")
    print("✗ Input lost!")

    query_with_input = with_input(query)
    print(f"\nWith input: {getattr(query_with_input, 'name', str(query_with_input))}")
    print(f"Type: {query_with_input.dom.name} → ...")

    result_with_input = execute(query_with_input, gene)
    print(f"\nResult: {result_with_input}")
    print("✓ Both input and output preserved!")

    print("\n" + "=" * 80)
    print("Example 3: keep_first_and_last() - Skip Intermediate")
    print("=" * 80)

    query_skip = keep_first_and_last(codes_for, associated_with)
    print(f"\nQuery: {getattr(query_skip, 'name', str(query_skip))}")
    print(f"Type: {query_skip.dom.name} → ...")

    result_skip = execute(query_skip, gene)
    print(f"\nResult: {result_skip}")
    print(f"  Input (Gene): {result_skip[0]}")
    print(f"  Output (Disease): {result_skip[1]}")
    print("✓ Intermediate (Protein) skipped")

    print("\n" + "=" * 80)
    print("Example 4: keep_all_three() - Full Path")
    print("=" * 80)

    query_all = keep_all_three(codes_for, associated_with)
    print(f"\nQuery: {getattr(query_all, 'name', str(query_all))}")
    print(f"Type: {query_all.dom.name} → ...")

    result_all = execute(query_all, gene)
    print(f"\nResult: {result_all}")
    print(f"  Input (Gene): {result_all[0]}")
    print(f"  Intermediate (Protein): {result_all[1]}")
    print(f"  Output (Disease): {result_all[2]}")
    print("✓ All three values preserved!")

    print("\n" + "=" * 80)
    print("Example 5: Projections - Extract Components")
    print("=" * 80)

    pi1 = FirstProjection(Gene, Disease)
    pi2 = SecondProjection(Gene, Disease)

    pair = (gene, "breast_cancer")
    print(f"\nPair: {pair}")

    first = execute(pi1, pair)
    print(f"π₁ (first): {first}")

    second = execute(pi2, pair)
    print(f"π₂ (second): {second}")
    print("✓ Projection morphisms work")

    print("\n" + "=" * 80)
    print("Summary: What We Built")
    print("=" * 80)

    print("""
    Cartesian Monoidal Structure:

    1. Diagonal: Δ_A : A → (A ⊗ A)
       - Duplicates values
       - Makes monoidal category cartesian

    2. Projections: π₁, π₂
       - Extract components from products
       - Enable pattern matching on results

    3. Helper Functions:
       - with_input(f): Return (input, output)
       - keep_first_and_last(f, g): Return (input, final output)
       - keep_all_three(f, g): Return (input, intermediate, output)

    4. Type-Safe Composition:
       - All operations preserve types
       - Compiler/type checker can verify correctness
       - Works with any backend

    Next Steps:
    - Add to quiver.monoidal module
    - Implement for RelationalMorphism
    - Update backends to compile tensor products
    - Add laws/property tests
    """)

    print("\n" + "=" * 80)
    print("Mathematical Correctness")
    print("=" * 80)

    print("""
    This approach is mathematically sound because:

    1. Uses proven category theory (cartesian monoidal categories)
    2. Satisfies coherence laws:
       - (Δ ⊗ id) ∘ Δ = (id ⊗ Δ) ∘ Δ  (coassociativity)
       - σ ∘ Δ = Δ  (cocommutativity)
    3. Composes properly with other operations
    4. Backend-agnostic (SQL, Cypher, etc. can all compile it)

    Compare to ad-hoc solutions:
    - ✗ Wrapper classes: Not composable
    - ✗ Special execute() flags: Not type-safe
    - ✓ Cartesian structure: Mathematically rigorous!
    """)
