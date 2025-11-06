"""
Tests for Batch processing morphism.

Tests the Batch morphism functionality including:
- Sequential and parallel execution
- Effect tracking
- Error handling (fail-fast vs collect errors)
- Cost scaling
- Type safety
"""

import pytest
from quiver import Batch, Effect, Morphism, Ty, batch, execute
from quiver.morphisms import Transform


# =================================================================
# Test Fixtures
# =================================================================


class AddN(Morphism):
    """Pure morphism: add n to input."""

    effects = Effect.PURE

    def __init__(self, name: str, n: int):
        Int = Ty("Int")
        super().__init__(name, Int, Int, n=n)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data + self.n


class MultiplyN(Morphism):
    """Pure morphism: multiply input by n."""

    effects = Effect.PURE

    def __init__(self, name: str, n: int):
        Int = Ty("Int")
        super().__init__(name, Int, Int, n=n)
        self.n = n

    def execute_impl(self, data: int) -> int:
        return data * self.n


class FakeNetworkCall(Morphism):
    """Effectful morphism: simulates network call."""

    effects = Effect.NETWORK | Effect.TIME

    def __init__(self, name: str):
        Int = Ty("Int")
        super().__init__(name, Int, Int)

    def execute_impl(self, data: int) -> int:
        # Simulates fetching data over network
        return data + 100


class FailOnNegative(Morphism):
    """Morphism that fails on negative numbers."""

    effects = Effect.PURE

    def __init__(self):
        Int = Ty("Int")
        super().__init__("fail_on_negative", Int, Int)

    def execute_impl(self, data: int) -> int:
        if data < 0:
            raise ValueError(f"Negative number not allowed: {data}")
        return data * 2


# =================================================================
# Basic Batch Tests
# =================================================================


class TestBatchBasics:
    """Test basic Batch functionality."""

    def test_batch_creation(self):
        """Test creating a Batch morphism."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner)

        # Verify types
        assert "List[Int]" in str(batch_morphism.dom)
        assert "List[Int]" in str(batch_morphism.cod)
        assert batch_morphism.inner == inner

    def test_batch_empty_list(self):
        """Test Batch with empty list."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner)

        result = execute(batch_morphism, [])
        assert result == []

    def test_batch_single_item(self):
        """Test Batch with single item."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner)

        result = execute(batch_morphism, [5])
        assert result == [15]

    def test_batch_multiple_items(self):
        """Test Batch with multiple items."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner)

        result = execute(batch_morphism, [1, 2, 3, 4, 5])
        assert result == [11, 12, 13, 14, 15]

    def test_batch_convenience_function(self):
        """Test batch() convenience function."""
        inner = MultiplyN("mult_2", 2)
        batch_morphism = batch(inner)

        assert isinstance(batch_morphism, Batch)
        result = execute(batch_morphism, [1, 2, 3])
        assert result == [2, 4, 6]


# =================================================================
# Effect Tracking Tests
# =================================================================


class TestBatchEffectTracking:
    """Test that Batch correctly tracks effects."""

    def test_batch_pure_morphism(self):
        """Batch of pure morphism should be pure."""
        inner = AddN("add_1", 1)
        batch_morphism = Batch(inner)

        assert batch_morphism.effects == Effect.PURE
        assert batch_morphism.effects == Effect.PURE

    def test_batch_effectful_morphism(self):
        """Batch of effectful morphism should inherit effects."""
        inner = FakeNetworkCall("network")
        batch_morphism = Batch(inner)

        # Should have NETWORK | TIME from inner morphism
        assert Effect.NETWORK in batch_morphism.effects
        assert Effect.TIME in batch_morphism.effects
        assert batch_morphism.effects != Effect.PURE

    def test_batch_preserves_inner_effects(self):
        """Batch should preserve all effects from inner morphism."""
        Int = Ty("Int")

        class ComplexEffects(Morphism):
            effects = Effect.NETWORK | Effect.DATABASE | Effect.TIME

            def __init__(self):
                super().__init__("complex", Int, Int)

            def execute_impl(self, data: int) -> int:
                return data

        inner = ComplexEffects()
        batch_morphism = Batch(inner)

        # All effects should be preserved
        assert Effect.NETWORK in batch_morphism.effects
        assert Effect.DATABASE in batch_morphism.effects
        assert Effect.TIME in batch_morphism.effects


# =================================================================
# Execution Mode Tests
# =================================================================


class TestBatchExecutionModes:
    """Test sequential vs parallel execution modes."""

    def test_batch_sequential_execution(self):
        """Test explicit sequential execution."""
        inner = AddN("add_5", 5)
        batch_morphism = Batch(inner, parallel=False)

        assert batch_morphism.parallel is False
        result = execute(batch_morphism, [1, 2, 3])
        assert result == [6, 7, 8]

    def test_batch_parallel_mode_for_pure(self):
        """Test that parallel mode is auto-enabled for pure morphisms."""
        inner = AddN("add_5", 5)
        batch_morphism = Batch(inner)  # parallel=None (auto)

        # Pure morphisms should auto-enable parallel
        assert batch_morphism.parallel is True

    def test_batch_sequential_mode_for_effectful(self):
        """Test that sequential mode is auto-enabled for effectful morphisms."""
        inner = FakeNetworkCall("network")
        batch_morphism = Batch(inner)  # parallel=None (auto)

        # Effectful morphisms should auto-disable parallel
        assert batch_morphism.parallel is False

    def test_batch_force_parallel(self):
        """Test forcing parallel execution."""
        inner = FakeNetworkCall("network")
        batch_morphism = Batch(inner, parallel=True)

        assert batch_morphism.parallel is True
        # Note: Current implementation falls back to sequential
        # This test verifies the flag is set correctly

    def test_batch_force_sequential(self):
        """Test forcing sequential execution."""
        inner = AddN("add_5", 5)
        batch_morphism = Batch(inner, parallel=False)

        assert batch_morphism.parallel is False


# =================================================================
# Error Handling Tests
# =================================================================


class TestBatchErrorHandling:
    """Test error handling in batch processing."""

    def test_batch_fail_fast_default(self):
        """Test that fail_fast is True by default."""
        inner = FailOnNegative()
        batch_morphism = Batch(inner)

        assert batch_morphism.fail_fast is True

    def test_batch_fail_fast_stops_on_error(self):
        """Test that fail_fast=True stops on first error."""
        inner = FailOnNegative()
        batch_morphism = Batch(inner, fail_fast=True)

        # Should raise on first negative number
        with pytest.raises(ValueError, match="Negative number not allowed"):
            execute(batch_morphism, [1, 2, -3, 4, 5])

    def test_batch_collect_errors(self):
        """Test that fail_fast=False collects all errors."""
        inner = FailOnNegative()
        batch_morphism = Batch(inner, fail_fast=False)

        # Should collect errors instead of raising
        result = execute(batch_morphism, [1, -2, 3, -4, 5])

        # Successful results
        assert result[0] == 2  # 1 * 2
        assert result[2] == 6  # 3 * 2
        assert result[4] == 10  # 5 * 2

        # Error results
        assert isinstance(result[1], dict)
        assert "error" in result[1]
        assert isinstance(result[3], dict)
        assert "error" in result[3]

    def test_batch_type_error_on_non_list(self):
        """Test that Batch raises TypeError for non-list input."""
        inner = AddN("add_1", 1)
        batch_morphism = Batch(inner)

        with pytest.raises(TypeError, match="Input type mismatch"):
            execute(batch_morphism, 42)  # Not a list


# =================================================================
# Cost Tracking Tests
# =================================================================


class TestBatchCostTracking:
    """Test that Batch correctly tracks costs."""

    def test_batch_cost_scales_with_batch_size(self):
        """Test that cost scales with batch size."""
        inner = AddN("add_1", 1)
        inner.cost = 10.0  # Set explicit cost

        batch_morphism = Batch(inner)

        # Execute with batch of 5
        execute(batch_morphism, [1, 2, 3, 4, 5])

        # Cost should be 5 * 10.0 = 50.0
        assert batch_morphism.cost == 50.0

    def test_batch_cost_updates_on_execution(self):
        """Test that cost is updated during execution."""
        inner = AddN("add_1", 1)
        inner.cost = 1.0

        batch_morphism = Batch(inner)

        # Execute with different batch sizes
        execute(batch_morphism, [1, 2, 3])
        assert batch_morphism.cost == 3.0

        execute(batch_morphism, [1, 2, 3, 4, 5, 6])
        assert batch_morphism.cost == 6.0


# =================================================================
# Integration Tests
# =================================================================


class TestBatchIntegration:
    """Test Batch integration with other morphisms."""

    def test_batch_composition_with_transform(self):
        """Test composing Batch with other morphisms."""
        # Create a batch morphism
        inner = AddN("add_10", 10)
        batch_add = Batch(inner)

        # Create a transform to sum the results
        ListInt = Ty("List[Int]")
        Int = Ty("Int")

        class SumList(Transform):
            def __init__(self):
                super().__init__("sum", ListInt, Int)

            def execute_impl(self, data: list) -> int:
                return sum(data)

        sum_morphism = SumList()

        # Compose: batch >> sum
        pipeline = batch_add >> sum_morphism

        # Execute
        result = execute(pipeline, [1, 2, 3, 4, 5])

        # Should be sum of [11, 12, 13, 14, 15] = 65
        assert result == 65

    def test_batch_with_nested_data(self):
        """Test Batch with complex nested data structures."""
        Bill = Ty("Bill")
        ProcessedBill = Ty("ProcessedBill")

        class ProcessBill(Morphism):
            effects = Effect.PURE

            def __init__(self):
                super().__init__("process_bill", Bill, ProcessedBill)

            def execute_impl(self, bill: dict) -> dict:
                return {
                    "id": bill["id"],
                    "title_upper": bill["title"].upper(),
                    "processed": True,
                }

        process = ProcessBill()
        batch_process = Batch(process)

        bills = [
            {"id": "HB-1", "title": "first bill"},
            {"id": "HB-2", "title": "second bill"},
            {"id": "HB-3", "title": "third bill"},
        ]

        results = execute(batch_process, bills)

        assert len(results) == 3
        assert results[0]["title_upper"] == "FIRST BILL"
        assert results[1]["title_upper"] == "SECOND BILL"
        assert results[2]["title_upper"] == "THIRD BILL"
        assert all(r["processed"] for r in results)


# =================================================================
# Repr Tests
# =================================================================


class TestBatchRepr:
    """Test Batch string representation."""

    def test_batch_repr_sequential(self):
        """Test repr for sequential batch."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner, parallel=False)

        repr_str = repr(batch_morphism)
        assert "Batch" in repr_str
        assert "add_10" in repr_str
        assert "sequential" in repr_str

    def test_batch_repr_parallel(self):
        """Test repr for parallel batch."""
        inner = AddN("add_10", 10)
        batch_morphism = Batch(inner, parallel=True)

        repr_str = repr(batch_morphism)
        assert "Batch" in repr_str
        assert "add_10" in repr_str
        assert "parallel" in repr_str
