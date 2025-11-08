"""
Tests for determinism tracking and non-deterministic morphisms.

Tests the is_deterministic flag, cost ranges, and caching safety checks
added in Phase 1 of LLM integration.
"""

import pytest

from quiver.cache.backend import InMemoryCache
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects import CostRange, DeterministicCost, Effect, ensure_cost_estimate
from quiver.morphisms import LLMPrompt, Transform, with_cache


# Test types
IntType = DataType("Int", int)
StrType = DataType("Str", str)


class MockTransform(Transform):
    """Mock pure transform for testing."""

    def execute_impl(self, data):
        return data * 2


class MockLLM(LLMPrompt):
    """Mock LLM morphism for testing."""

    def __init__(self, name: str, temperature: float = 0.7, **kwargs):
        super().__init__(name, StrType, StrType, model="mock", **kwargs)
        self.temperature = temperature

    @property
    def is_deterministic(self) -> bool:
        """LLM is deterministic only when temperature=0."""
        return self.temperature == 0.0

    def execute_impl(self, data: str) -> str:
        """Mock execution - just append a suffix."""
        return f"{data}_response"


# ========================================================================
# Test is_deterministic flag
# ========================================================================


def test_pure_morphism_is_deterministic():
    """Pure morphisms should be deterministic."""
    transform = MockTransform("double", IntType, IntType)
    assert transform.is_deterministic
    assert transform.effects == Effect.PURE


def test_llm_with_sampling_is_non_deterministic():
    """LLM with temperature>0 should be non-deterministic."""
    llm = MockLLM("mock_llm", temperature=0.7)
    assert not llm.is_deterministic
    assert Effect.RANDOM in llm.effects


def test_llm_with_temperature_zero_is_deterministic():
    """LLM with temperature=0 should be deterministic."""
    llm = MockLLM("mock_llm", temperature=0.0)
    assert llm.is_deterministic
    assert Effect.RANDOM in llm.effects  # Still has RANDOM effect
    # But overrides is_deterministic to True


def test_morphism_stats_includes_determinism():
    """Stats should include is_deterministic field."""
    transform = MockTransform("double", IntType, IntType)
    stats = transform.stats()

    assert "is_deterministic" in stats
    assert stats["is_deterministic"] is True

    llm = MockLLM("mock_llm", temperature=0.7)
    llm_stats = llm.stats()
    assert llm_stats["is_deterministic"] is False


# ========================================================================
# Test CostRange for uncertain costs
# ========================================================================


def test_deterministic_cost_basic():
    """DeterministicCost should wrap a fixed value."""
    cost = DeterministicCost(10.0)
    assert cost.lower_bound() == 10.0
    assert cost.upper_bound() == 10.0
    assert float(cost) == 10.0


def test_deterministic_cost_addition():
    """Adding deterministic costs should work."""
    cost1 = DeterministicCost(5.0)
    cost2 = DeterministicCost(3.0)
    total = cost1 + cost2

    assert isinstance(total, DeterministicCost)
    assert total.lower_bound() == 8.0


def test_deterministic_cost_multiplication():
    """Scaling deterministic cost should work."""
    cost = DeterministicCost(2.0)
    scaled = cost * 5

    assert isinstance(scaled, DeterministicCost)
    assert scaled.lower_bound() == 10.0


def test_cost_range_basic():
    """CostRange should track min/max bounds."""
    cost = CostRange(min=1.0, max=10.0)
    assert cost.lower_bound() == 1.0
    assert cost.upper_bound() == 10.0
    assert cost.expected_value() == 5.5  # Midpoint


def test_cost_range_addition():
    """Adding cost ranges should compound bounds."""
    cost1 = CostRange(min=1.0, max=5.0)
    cost2 = CostRange(min=2.0, max=8.0)
    total = cost1 + cost2

    assert isinstance(total, CostRange)
    assert total.lower_bound() == 3.0  # 1 + 2
    assert total.upper_bound() == 13.0  # 5 + 8


def test_cost_range_multiplication():
    """Scaling cost range should scale both bounds."""
    cost = CostRange(min=1.0, max=5.0)
    scaled = cost * 3

    assert isinstance(scaled, CostRange)
    assert scaled.lower_bound() == 3.0
    assert scaled.upper_bound() == 15.0


def test_deterministic_plus_range():
    """Adding deterministic and range costs should work."""
    det = DeterministicCost(10.0)
    rng = CostRange(min=1.0, max=5.0)
    total = det + rng

    assert isinstance(total, CostRange)
    assert total.lower_bound() == 11.0
    assert total.upper_bound() == 15.0


def test_ensure_cost_estimate_with_float():
    """ensure_cost_estimate should convert float to DeterministicCost."""
    cost = ensure_cost_estimate(10.0)
    assert isinstance(cost, DeterministicCost)
    assert cost.lower_bound() == 10.0


def test_ensure_cost_estimate_with_existing():
    """ensure_cost_estimate should pass through existing CostEstimate."""
    orig = CostRange(min=1.0, max=5.0)
    cost = ensure_cost_estimate(orig)
    assert cost is orig


def test_cost_range_validation():
    """CostRange should validate min <= max."""
    with pytest.raises(ValueError, match="cannot be less than minimum"):
        CostRange(min=10.0, max=5.0)


def test_cost_range_negative():
    """CostRange should reject negative costs."""
    with pytest.raises(ValueError, match="cannot be negative"):
        CostRange(min=-1.0, max=5.0)


# ========================================================================
# Test caching safety checks
# ========================================================================


def test_cache_deterministic_morphism():
    """Caching a deterministic morphism should work."""
    transform = MockTransform("double", IntType, IntType)
    cache = InMemoryCache()

    cached = with_cache(transform, cache)
    assert cached is not None


def test_cache_non_deterministic_raises_error():
    """Caching a non-deterministic morphism should raise ValueError."""
    llm = MockLLM("mock_llm", temperature=0.7)
    cache = InMemoryCache()

    with pytest.raises(ValueError, match="Cannot cache non-deterministic morphism"):
        with_cache(llm, cache)


def test_cache_llm_with_temperature_zero():
    """Caching an LLM with temperature=0 should work (deterministic)."""
    llm = MockLLM("mock_llm", temperature=0.0)
    cache = InMemoryCache()

    cached = with_cache(llm, cache)
    assert cached is not None


def test_cached_morphism_actually_caches():
    """CachedMorphism should return cached results on repeat calls."""
    transform = MockTransform("double", IntType, IntType)
    cache = InMemoryCache()
    cached = with_cache(transform, cache)

    # First call - cache miss
    result1 = cached.execute(5)
    assert result1 == 10

    # Second call - should hit cache
    result2 = cached.execute(5)
    assert result2 == 10

    # Check stats
    stats = cached.cache_stats()
    assert stats["cache_hits"] == 1
    assert stats["cache_misses"] == 1
    assert stats["total_requests"] == 2


def test_cached_morphism_different_inputs():
    """CachedMorphism should cache different inputs separately."""
    transform = MockTransform("double", IntType, IntType)
    cache = InMemoryCache()
    cached = with_cache(transform, cache)

    result1 = cached.execute(5)
    result2 = cached.execute(10)
    result3 = cached.execute(5)  # Should hit cache

    assert result1 == 10
    assert result2 == 20
    assert result3 == 10

    stats = cached.cache_stats()
    assert stats["cache_hits"] == 1  # Third call hit cache
    assert stats["cache_misses"] == 2  # First two calls missed


def test_cached_morphism_invalidation():
    """Invalidating cache should force re-execution."""
    transform = MockTransform("double", IntType, IntType)
    cache = InMemoryCache()
    cached = with_cache(transform, cache)

    # Cache it
    result1 = cached.execute(5)
    assert result1 == 10

    # Invalidate
    cached.invalidate(5)

    # Should miss cache now
    result2 = cached.execute(5)
    assert result2 == 10

    stats = cached.cache_stats()
    assert stats["cache_misses"] == 2  # Both calls missed


def test_cached_morphism_clear():
    """Clearing cache should remove all entries."""
    transform = MockTransform("double", IntType, IntType)
    cache = InMemoryCache()
    cached = with_cache(transform, cache)

    # Cache multiple values
    cached.execute(5)
    cached.execute(10)
    cached.execute(15)

    # Clear
    cached.clear_cache()

    # All should miss now
    cached.execute(5)
    cached.execute(10)

    stats = cached.cache_stats()
    assert stats["cache_misses"] == 5  # 3 initial + 2 after clear


# ========================================================================
# Test effect tracking integration
# ========================================================================


def test_deterministic_based_on_effects():
    """is_deterministic should be based on Effect.RANDOM."""

    class DeterministicAPI(Morphism):
        """API call without randomness - deterministic."""

        effects = Effect.NETWORK | Effect.TIME

        def __init__(self):
            super().__init__("api", StrType, StrType)

        def execute_impl(self, data):
            return f"result_{data}"

    class NonDeterministicAPI(Morphism):
        """API call with randomness - non-deterministic."""

        effects = Effect.NETWORK | Effect.RANDOM | Effect.TIME

        def __init__(self):
            super().__init__("random_api", StrType, StrType)

        def execute_impl(self, data):
            return f"result_{data}"

    det_api = DeterministicAPI()
    assert det_api.is_deterministic  # No RANDOM

    non_det_api = NonDeterministicAPI()
    assert not non_det_api.is_deterministic  # Has RANDOM


# ========================================================================
# Integration tests
# ========================================================================


def test_llm_integration_flow():
    """Test the complete flow: LLM morphism with effects, costs, caching."""

    # Create LLM with sampling (non-deterministic)
    llm_sample = MockLLM("sample_llm", temperature=0.7)

    # Check effects
    assert Effect.RANDOM in llm_sample.effects
    assert Effect.NETWORK in llm_sample.effects
    assert not llm_sample.is_deterministic

    # Cannot cache
    cache = InMemoryCache()
    with pytest.raises(ValueError):
        with_cache(llm_sample, cache)

    # Create LLM with temperature=0 (deterministic)
    llm_det = MockLLM("det_llm", temperature=0.0)
    assert llm_det.is_deterministic

    # Can cache
    cached_llm = with_cache(llm_det, cache)

    # Use it
    result1 = cached_llm.execute("hello")
    result2 = cached_llm.execute("hello")

    assert result1 == "hello_response"
    assert result2 == "hello_response"

    # Second call hit cache
    stats = cached_llm.cache_stats()
    assert stats["cache_hits"] == 1


def test_cost_composition():
    """Test that costs compose through morphism composition."""
    # This is a conceptual test - actual composition happens in Morphism.__rshift__
    # Here we just verify the cost arithmetic works

    # Deterministic costs
    cost1 = DeterministicCost(10.0)
    cost2 = DeterministicCost(20.0)
    total_det = cost1 + cost2
    assert total_det.lower_bound() == 30.0

    # Uncertain costs
    llm_cost = CostRange(min=5.0, max=50.0)
    api_cost = CostRange(min=1.0, max=10.0)
    total_uncertain = llm_cost + api_cost

    assert total_uncertain.lower_bound() == 6.0
    assert total_uncertain.upper_bound() == 60.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
