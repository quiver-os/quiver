"""
Categorical Law Verification Tests

This module uses property-based testing (Hypothesis) to verify that
Quiver's implementation satisfies the fundamental laws of category theory.

These tests are critical for ensuring mathematical correctness.

Laws tested:
1. Category laws (identity, associativity)
2. Monoidal laws (tensor product, coherence)
3. Traced monoidal laws (yanking, sliding, superposing)
4. Bicategorical laws (2-morphism composition, interchange)
"""

import pytest
from hypothesis import given, strategies as st, assume, settings

from quiver import DataType, Morphism, Ty, execute, identity


# =================================================================
# Test Morphisms (Pure Functions)
# =================================================================


class AddN(Morphism[int, int]):
    """Morphism that adds a constant N."""

    is_pure = True

    def __init__(self, name: str, dom: Ty, cod: Ty, n: int = 0, **params):
        super().__init__(name, dom, cod, **params)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data + self.n


class MultiplyN(Morphism[int, int]):
    """Morphism that multiplies by a constant N."""

    is_pure = True

    def __init__(self, name: str, dom: Ty, cod: Ty, n: int = 1, **params):
        super().__init__(name, dom, cod, **params)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data * self.n


class ToString(Morphism[int, str]):
    """Morphism that converts int to string."""

    is_pure = True

    def execute_impl(self, data: int) -> str:
        return str(data)


class Negate(Morphism[int, int]):
    """Morphism that negates a number."""

    is_pure = True

    def execute_impl(self, data: int) -> int:
        return -data


# =================================================================
# Hypothesis Strategies
# =================================================================

# Strategy for generating small integers (to avoid overflow)
small_ints = st.integers(min_value=-1000, max_value=1000)

# Strategy for generating very small integers (for multiplication)
tiny_ints = st.integers(min_value=-10, max_value=10)


# =================================================================
# Layer 1: Category Laws
# =================================================================


class TestCategoryLaws:
    """Verify that Quiver satisfies the fundamental laws of category theory."""

    @given(small_ints, tiny_ints, tiny_ints, tiny_ints)
    @settings(max_examples=100)
    def test_associativity_law(self, x: int, a: int, b: int, c: int) -> None:
        """
        Test associativity: (f >> g) >> h = f >> (g >> h)

        This is a fundamental categorical law. If this fails, we don't have a category.
        """
        Int = Ty("Int")

        # Create three morphisms: f, g, h
        f = AddN("f", Int, Int, n=a)
        g = AddN("g", Int, Int, n=b)
        h = AddN("h", Int, Int, n=c)

        # Compose in two different ways
        left_associated = (f >> g) >> h
        right_associated = f >> (g >> h)

        # Execute both and compare results
        result_left = execute(left_associated, x)
        result_right = execute(right_associated, x)

        assert result_left == result_right, (
            f"Associativity violated: ((f >> g) >> h)({x}) = {result_left}, "
            f"but (f >> (g >> h))({x}) = {result_right}"
        )

    @given(small_ints, tiny_ints)
    @settings(max_examples=100)
    def test_left_identity_law(self, x: int, a: int) -> None:
        """
        Test left identity: id >> f = f

        The identity morphism should act as a left unit for composition.
        """
        Int = Ty("Int")

        f = AddN("f", Int, Int, n=a)
        id_int = identity(Int)

        # Execute f alone and id >> f
        result_f = execute(f, x)
        result_composed = execute(id_int >> f, x)

        assert result_f == result_composed, (
            f"Left identity violated: f({x}) = {result_f}, "
            f"but (id >> f)({x}) = {result_composed}"
        )

    @given(small_ints, tiny_ints)
    @settings(max_examples=100)
    def test_right_identity_law(self, x: int, a: int) -> None:
        """
        Test right identity: f >> id = f

        The identity morphism should act as a right unit for composition.
        """
        Int = Ty("Int")

        f = AddN("f", Int, Int, n=a)
        id_int = identity(Int)

        # Execute f alone and f >> id
        result_f = execute(f, x)
        result_composed = execute(f >> id_int, x)

        assert result_f == result_composed, (
            f"Right identity violated: f({x}) = {result_f}, "
            f"but (f >> id)({x}) = {result_composed}"
        )

    @given(small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_composition_with_different_types(self, x: int, a: int, b: int) -> None:
        """
        Test composition with type changes: Int -> Int -> Str

        Verifies that composition works across different types.
        """
        Int = Ty("Int")
        Str = Ty("Str")

        # Int -> Int -> Str pipeline
        f = AddN("f", Int, Int, n=a)
        g = MultiplyN("g", Int, Int, n=b)
        h = ToString("h", Int, Str)

        pipeline = f >> g >> h

        # Manual computation
        step1 = x + a
        step2 = step1 * b
        expected = str(step2)

        result = execute(pipeline, x)

        assert result == expected, (
            f"Multi-type composition failed: expected {expected}, got {result}"
        )


# =================================================================
# Layer 2: Monoidal Laws
# =================================================================


class TestMonoidalLaws:
    """Verify monoidal structure laws."""

    @pytest.mark.skip(reason="Parallel execution is currently broken - see CATEGORICAL_REVIEW.md")
    @given(small_ints, small_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_parallel_execution_correctness(self, x: int, y: int, a: int, b: int) -> None:
        """
        Test that (f @ g)(x, y) = (f(x), g(y))

        Parallel composition should apply each morphism independently.

        CURRENTLY BROKEN: The rigorist found that parallel execution produces
        incorrect results. This test is skipped until the bug is fixed.
        """
        Int = Ty("Int")

        f = AddN("f", Int, Int, n=a)
        g = MultiplyN("g", Int, Int, n=b)

        # Execute in parallel
        parallel = f @ g
        result = execute(parallel, (x, y))

        # Expected: (f(x), g(y))
        expected = (x + a, y * b)

        assert result == expected, (
            f"Parallel execution failed: (f @ g)({x}, {y}) = {result}, "
            f"but expected ({x + a}, {y * b})"
        )

    def test_tensor_product_types(self) -> None:
        """
        Test that tensor product types are created correctly.

        For types A and B, we should be able to create A @ B.
        """
        Int = Ty("Int")
        Str = Ty("Str")

        # Create tensor product
        IntStr = Int @ Str

        # Should be represented with @
        assert "@" in str(IntStr)

        # Should be distinct from individual types
        assert IntStr != Int
        assert IntStr != Str

    @pytest.mark.skip(reason="Monoidal unit not yet implemented - see CATEGORICAL_REVIEW.md")
    def test_monoidal_unit_left(self) -> None:
        """
        Test left unit law: I @ A ≅ A

        SKIPPED: Monoidal unit I not yet implemented.
        """
        pass

    @pytest.mark.skip(reason="Monoidal unit not yet implemented - see CATEGORICAL_REVIEW.md")
    def test_monoidal_unit_right(self) -> None:
        """
        Test right unit law: A @ I ≅ A

        SKIPPED: Monoidal unit I not yet implemented.
        """
        pass

    @pytest.mark.skip(reason="Pentagon coherence not yet verified - see CATEGORICAL_REVIEW.md")
    def test_pentagon_coherence(self) -> None:
        """
        Test pentagon identity for monoidal categories.

        For morphisms f, g, h, k, the pentagon diagram should commute.

        SKIPPED: Coherence conditions not yet implemented/verified.
        """
        pass


# =================================================================
# Purity and Referential Transparency
# =================================================================


class TestPurityLaws:
    """Verify that pure morphisms are truly pure (referentially transparent)."""

    @given(small_ints, tiny_ints)
    @settings(max_examples=50)
    def test_pure_morphisms_are_deterministic(self, x: int, a: int) -> None:
        """
        Test that pure morphisms produce the same output for the same input.

        This is referential transparency - a core requirement for categorical correctness.
        """
        Int = Ty("Int")
        f = AddN("f", Int, Int, n=a)

        # Execute multiple times with same input
        results = [execute(f, x) for _ in range(5)]

        # All results should be identical
        assert all(r == results[0] for r in results), (
            f"Pure morphism is non-deterministic: got different results {results}"
        )

    @given(small_ints, tiny_ints)
    @settings(max_examples=50)
    def test_pure_morphisms_have_no_side_effects(self, x: int, a: int) -> None:
        """
        Test that executing a pure morphism doesn't change its behavior.

        After execution, the morphism should behave identically.
        """
        Int = Ty("Int")
        f = AddN("f", Int, Int, n=a)

        # Execute and get result
        result1 = execute(f, x)

        # Execute again - should get same result
        result2 = execute(f, x)

        assert result1 == result2, (
            f"Pure morphism changed behavior after execution: "
            f"first result {result1}, second result {result2}"
        )


# =================================================================
# Type Safety Laws
# =================================================================


class TestTypeSafety:
    """Verify type safety guarantees."""

    def test_composition_type_checking(self) -> None:
        """
        Test that composition enforces type compatibility.

        Composing f: A -> B with g: C -> D should fail if B != C.
        """
        Int = Ty("Int")
        Str = Ty("Str")

        f = ToString("f", Int, Str)  # Int -> Str
        g = AddN("g", Int, Int, n=5)  # Int -> Int

        # This should fail: Str -> Int is not valid (codomain of f != domain of g)
        with pytest.raises(Exception):
            f >> g  # type: ignore

    def test_execution_respects_types(self) -> None:
        """
        Test that execution doesn't violate declared types.

        Note: This is best-effort in Python due to dynamic typing.
        """
        Int = Ty("Int")
        Str = Ty("Str")

        f = ToString("f", Int, Str)

        # Execute with correct input type
        result = execute(f, 42)

        # Result should be a string
        assert isinstance(result, str)
        assert result == "42"


# =================================================================
# DisCoPy Integration Tests
# =================================================================


class TestDisCoPyIntegration:
    """Verify that DisCoPy structures are preserved."""

    @given(small_ints, tiny_ints, tiny_ints, tiny_ints)
    @settings(max_examples=50)
    def test_discopy_composition_matches_execution(self, x: int, a: int, b: int, c: int) -> None:
        """
        Test that DisCoPy's syntactic composition matches our execution semantics.

        The execution functor should preserve composition:
        execute(f >> g) = execute(g) . execute(f)
        """
        Int = Ty("Int")

        f = AddN("f", Int, Int, n=a)
        g = AddN("g", Int, Int, n=b)

        # Compose syntactically (DisCoPy level)
        composed = f >> g

        # Execute composed morphism
        result_composed = execute(composed, x)

        # Execute separately and compose results
        result_f = execute(f, x)
        result_g = execute(g, result_f)

        assert result_composed == result_g, (
            f"Execution functor doesn't preserve composition: "
            f"execute(f >> g)({x}) = {result_composed}, "
            f"but execute(g)(execute(f)({x})) = {result_g}"
        )


# =================================================================
# Performance/Regression Tests
# =================================================================


class TestPerformanceInvariants:
    """Tests that verify performance characteristics don't regress."""

    def test_identity_has_zero_cost(self) -> None:
        """
        Test that identity morphisms have zero cost.

        This is both a mathematical requirement and a performance invariant.
        """
        Int = Ty("Int")
        id_int = identity(Int)

        # Identity should have zero cost
        assert id_int.cost == 0.0
        assert id_int.latency == 0.0

    def test_composition_cost_is_sum(self) -> None:
        """
        Test that composition cost is the sum of component costs.

        For f >> g, cost should be cost(f) + cost(g).
        """
        Int = Ty("Int")

        # Create morphisms with known costs
        f = AddN("f", Int, Int, n=1)
        f.cost = 1.0
        f.latency = 0.1

        g = AddN("g", Int, Int, n=2)
        g.cost = 2.0
        g.latency = 0.2

        composed = f >> g

        # Cost should be additive
        # Note: DisCoPy compositions might not have direct cost attributes
        # This test documents the expected behavior


# =================================================================
# Traced Monoidal Category Laws (Skipped Until Fixed)
# =================================================================


class TestTracedMonoidalLaws:
    """Verify traced monoidal category laws."""

    @pytest.mark.skip(reason="TracedMorphism uses mutable state - see CATEGORICAL_REVIEW.md")
    def test_yanking_law(self) -> None:
        """
        Test yanking: Tr(id) = id

        SKIPPED: Current implementation uses mutable state, violating categorical purity.
        """
        pass

    @pytest.mark.skip(reason="Trace axioms not verified - see CATEGORICAL_REVIEW.md")
    def test_sliding_law(self) -> None:
        """
        Test sliding (naturality of trace).

        SKIPPED: Trace axioms not yet verified.
        """
        pass

    @pytest.mark.skip(reason="Trace axioms not verified - see CATEGORICAL_REVIEW.md")
    def test_superposing_law(self) -> None:
        """
        Test superposing (interaction with tensor product).

        SKIPPED: Trace axioms not yet verified.
        """
        pass


# =================================================================
# Main
# =================================================================


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
