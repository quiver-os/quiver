"""
Tests for Layer 6: Bicategorical Structure

Tests the bicategorical layer including:
- TwoMorphism (2-morphisms between morphisms)
- RewriteRule base class and registry
- Concrete rewrite rules (fusion, elimination)
- CostModel for comparing execution plans
- Optimizer for finding optimal plans
"""

import pytest
from quiver.core import DataType, Morphism, identity, execute
from quiver.morphisms import Transform, Filter
from quiver.bicategorical import (
    TwoMorphism,
    identity_2,
    RewriteRule,
    RewriteRuleRegistry,
    FilterFusion,
    TransformFusion,
    IdentityElimination,
    CostModel,
    DefaultCostModel,
    MonetaryCostModel,
    LatencyCostModel,
    Optimizer,
    optimize,
)


# =================================================================
# Test Fixtures
# =================================================================

@pytest.fixture
def types():
    """Common types for testing."""
    Int = DataType("Int")
    String = DataType("String")
    return {"Int": Int, "String": String}


@pytest.fixture
def simple_transforms(types):
    """Simple transform morphisms for testing."""
    Int = types["Int"]

    class Double(Transform):
        def __init__(self):
            super().__init__(name="double", dom=Int, cod=Int, cost=1.0, latency=10.0)

        def execute_impl(self, data):
            return data * 2

    class AddOne(Transform):
        def __init__(self):
            super().__init__(name="add_one", dom=Int, cod=Int, cost=1.0, latency=10.0)

        def execute_impl(self, data):
            return data + 1

    return {"double": Double(), "add_one": AddOne()}


@pytest.fixture
def simple_filters(types):
    """Simple filter morphisms for testing."""
    Int = types["Int"]

    class Evens(Filter):
        def __init__(self):
            super().__init__(
                name="evens",
                dom=Int,
                cod=Int,
                cost=0.5,
                latency=5.0,
                predicate=lambda x: x % 2 == 0,
            )

        def execute_impl(self, data):
            # Short-circuit if previous filter rejected the input
            if data is None:
                return None
            pred = self.params.get("predicate", lambda x: True)
            return data if pred(data) else None

    class Positives(Filter):
        def __init__(self):
            super().__init__(
                name="positives",
                dom=Int,
                cod=Int,
                cost=0.5,
                latency=5.0,
                predicate=lambda x: x > 0,
            )

        def execute_impl(self, data):
            # Short-circuit if previous filter rejected the input
            if data is None:
                return None
            pred = self.params.get("predicate", lambda x: True)
            return data if pred(data) else None

    return {"evens": Evens(), "positives": Positives()}


# =================================================================
# TwoMorphism Tests
# =================================================================

def test_two_morphism_basic(simple_transforms):
    """Test basic 2-morphism creation."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    # Create identity 2-morphism
    id_double = identity_2(double)

    assert id_double.source == double
    assert id_double.target == double
    assert id_double.preserve_semantics
    assert id_double.improvement == 0.0


def test_two_morphism_domain_codomain_check(simple_transforms, types):
    """Test that 2-morphism validates matching domains/codomains."""
    double = simple_transforms["double"]
    Int = types["Int"]
    String = types["String"]

    # Create morphism with different codomain
    class IntToString(Transform):
        def __init__(self):
            super().__init__(name="to_string", dom=Int, cod=String)

        def execute_impl(self, data):
            return str(data)

    int_to_string = IntToString()

    # Should raise ValueError - codomains don't match
    with pytest.raises(ValueError, match="codomain"):
        TwoMorphism(double, int_to_string, "invalid")


def test_two_morphism_inverse(simple_transforms):
    """Test inverse of 2-morphisms."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    # Create 2-morphism
    alpha = TwoMorphism(
        double,
        add_one,
        "double_to_add_one",
        preserve_semantics=True,
        improvement=0.5,
    )

    # Get inverse
    inv_alpha = alpha.inverse()

    assert inv_alpha.source == add_one
    assert inv_alpha.target == double
    assert inv_alpha.preserve_semantics
    assert inv_alpha.improvement == -0.5


def test_two_morphism_vertical_composition(simple_transforms):
    """Test vertical composition of 2-morphisms."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    # Create identity for a third morphism
    class Triple(Transform):
        def __init__(self):
            super().__init__(name="triple", dom=double.dom, cod=double.cod, cost=2.0)

        def execute_impl(self, data):
            return data * 3

    triple = Triple()

    # Create two 2-morphisms: double ⇒ add_one ⇒ triple
    alpha = TwoMorphism(double, add_one, "alpha", improvement=1.0)
    beta = TwoMorphism(add_one, triple, "beta", improvement=0.5)

    # Compose: beta • alpha
    composed = alpha.compose_vertical(beta)

    assert composed.source == double
    assert composed.target == triple
    assert composed.improvement == 1.5  # Additive


# =================================================================
# RewriteRule Tests
# =================================================================

def test_rewrite_rule_registry():
    """Test rewrite rule registry."""
    registry = RewriteRuleRegistry()

    # Create a simple rule
    class DummyRule(RewriteRule):
        def __init__(self):
            super().__init__("dummy", "A dummy rule", priority=5)

        def matches(self, morphism):
            return False

        def apply(self, morphism):
            return morphism

    rule = DummyRule()
    registry.register(rule)

    assert len(registry) == 1
    assert registry.get_rule("dummy") == rule

    # Test retrieval
    rules = registry.list_rules()
    assert len(rules) == 1
    assert rules[0].name == "dummy"


def test_rewrite_rule_priority_sorting():
    """Test that rules are sorted by priority."""
    registry = RewriteRuleRegistry()

    # Create rules with different priorities
    class LowPriority(RewriteRule):
        def __init__(self):
            super().__init__("low", "Low priority", priority=1)

        def matches(self, morphism):
            return False

        def apply(self, morphism):
            return morphism

    class HighPriority(RewriteRule):
        def __init__(self):
            super().__init__("high", "High priority", priority=10)

        def matches(self, morphism):
            return False

        def apply(self, morphism):
            return morphism

    # Register in reverse order
    registry.register(LowPriority())
    registry.register(HighPriority())

    rules = registry.list_rules()
    # Should be sorted: high priority first
    assert rules[0].name == "high"
    assert rules[1].name == "low"


# =================================================================
# FilterFusion Tests
# =================================================================

def test_filter_fusion_matches(simple_filters):
    """Test that FilterFusion matches consecutive filters."""
    evens = simple_filters["evens"]
    positives = simple_filters["positives"]

    rule = FilterFusion()

    # Single filter - should not match
    assert not rule.matches(evens)

    # Consecutive filters - should match
    composed = evens >> positives
    assert rule.matches(composed)


def test_filter_fusion_apply(simple_filters):
    """Test that FilterFusion fuses filters correctly."""
    from quiver.core.utils import get_total_cost

    evens = simple_filters["evens"]
    positives = simple_filters["positives"]

    rule = FilterFusion()
    composed = evens >> positives

    # Apply fusion
    fused = rule.apply(composed)

    # Check that we got a single morphism
    assert isinstance(fused, Filter)

    # Check that cost is lower (2 filters → 1 filter)
    # Use get_total_cost for diagrams
    original_cost = get_total_cost(composed)
    fused_cost = get_total_cost(fused)
    assert fused_cost < original_cost


# =================================================================
# TransformFusion Tests
# =================================================================

def test_transform_fusion_matches(simple_transforms):
    """Test that TransformFusion matches consecutive transforms."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    rule = TransformFusion()

    # Single transform - should not match
    assert not rule.matches(double)

    # Consecutive transforms - should match
    composed = double >> add_one
    assert rule.matches(composed)


def test_transform_fusion_apply(simple_transforms):
    """Test that TransformFusion fuses transforms correctly."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    rule = TransformFusion()
    composed = double >> add_one

    # Apply fusion
    fused = rule.apply(composed)

    # Check that we got a single morphism
    assert isinstance(fused, Transform)

    # Check that functionality is preserved
    # (double >> add_one)(5) = 5 * 2 + 1 = 11
    result = fused.execute(5)
    expected = add_one.execute(double.execute(5))
    assert result == expected


# =================================================================
# IdentityElimination Tests
# =================================================================

def test_identity_elimination_matches(simple_transforms, types):
    """Test that IdentityElimination matches compositions with identities."""
    double = simple_transforms["double"]
    Int = types["Int"]

    rule = IdentityElimination()

    # Single morphism - should not match
    assert not rule.matches(double)

    # Composition with identity - should match
    composed = double >> identity(Int)
    assert rule.matches(composed)


def test_identity_elimination_apply(simple_transforms, types):
    """Test that IdentityElimination removes identities."""
    double = simple_transforms["double"]
    Int = types["Int"]

    rule = IdentityElimination()
    composed = double >> identity(Int)

    # Apply elimination
    simplified = rule.apply(composed)

    # Should just be the double morphism
    # Note: May be wrapped in a Diagram, so check by execution
    result = simplified.execute(5)
    expected = double.execute(5)
    assert result == expected


# =================================================================
# CostModel Tests
# =================================================================

def test_default_cost_model(simple_transforms):
    """Test DefaultCostModel."""
    double = simple_transforms["double"]

    model = DefaultCostModel(latency_weight=0.1)
    cost = model.estimate_cost(double)

    # Cost should be: monetary (1.0) + latency_weight * latency (0.1 * 10.0)
    expected = double.cost + 0.1 * double.latency
    assert cost == pytest.approx(expected)


def test_monetary_cost_model(simple_transforms):
    """Test MonetaryCostModel."""
    double = simple_transforms["double"]

    model = MonetaryCostModel()
    cost = model.estimate_cost(double)

    # Should only return monetary cost
    assert cost == pytest.approx(double.cost)


def test_latency_cost_model(simple_transforms):
    """Test LatencyCostModel."""
    double = simple_transforms["double"]

    model = LatencyCostModel()
    cost = model.estimate_cost(double)

    # Should only return latency
    assert cost == pytest.approx(double.latency)


def test_cost_model_comparison(simple_transforms):
    """Test cost model comparison methods."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]

    # Make add_one cheaper
    add_one.cost = 0.5

    model = MonetaryCostModel()

    # add_one should be cheaper
    assert model.is_cheaper(add_one, double)
    assert model.compare(add_one, double) < 0

    # Improvement should be positive when going from expensive to cheap
    improvement = model.improvement(double, add_one)
    assert improvement > 0


# =================================================================
# Optimizer Tests
# =================================================================

def test_optimizer_greedy_strategy(simple_transforms, types):
    """Test greedy optimization strategy."""
    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]
    Int = types["Int"]

    # Create pipeline with unnecessary identity
    pipeline = double >> identity(Int) >> add_one

    optimizer = Optimizer(strategy="greedy", max_iterations=10)
    optimized = optimizer.optimize(pipeline)

    # Should have eliminated the identity
    stats = optimizer.get_stats()
    assert stats["rewrites_applied"] > 0


def test_optimizer_cost_reduction(simple_filters):
    """Test that optimizer reduces cost."""
    from quiver.core.utils import get_total_cost

    evens = simple_filters["evens"]
    positives = simple_filters["positives"]

    # Create pipeline with two filters
    pipeline = evens >> positives
    original_cost = get_total_cost(pipeline)

    optimizer = Optimizer(strategy="greedy")
    optimized = optimizer.optimize(pipeline)

    # Optimized should have lower cost
    optimized_cost = get_total_cost(optimized)
    assert optimized_cost < original_cost


def test_optimize_convenience_function(simple_filters):
    """Test the optimize() convenience function."""
    from quiver.core.utils import get_total_cost

    evens = simple_filters["evens"]
    positives = simple_filters["positives"]

    pipeline = evens >> positives
    optimized = optimize(pipeline, strategy="greedy")

    # Should return an optimized morphism
    assert get_total_cost(optimized) <= get_total_cost(pipeline)


# =================================================================
# Integration Tests
# =================================================================

def test_end_to_end_optimization(simple_transforms, simple_filters, types):
    """Test end-to-end optimization pipeline."""
    from quiver.core.utils import get_total_cost

    double = simple_transforms["double"]
    add_one = simple_transforms["add_one"]
    evens = simple_filters["evens"]
    positives = simple_filters["positives"]
    Int = types["Int"]

    # Create complex pipeline with redundancies
    pipeline = (
        double >>
        identity(Int) >>  # Unnecessary identity
        add_one >>
        evens >>
        positives  # Could be fused
    )

    original_cost = get_total_cost(pipeline)

    # Optimize
    optimizer = Optimizer(strategy="greedy", max_iterations=20)
    optimized = optimizer.optimize(pipeline)

    # Check that cost was reduced
    optimized_cost = get_total_cost(optimized)
    assert optimized_cost < original_cost

    # Check that functionality is preserved
    test_input = 5
    original_result = execute(pipeline, test_input)
    optimized_result = execute(optimized, test_input)

    # Note: Results might be None if filtered out, which is OK
    # The key is that both produce the same result
    assert original_result == optimized_result


def test_optimizer_statistics(simple_transforms, types):
    """Test that optimizer tracks statistics."""
    double = simple_transforms["double"]
    Int = types["Int"]

    pipeline = double >> identity(Int)

    optimizer = Optimizer(strategy="greedy")
    optimizer.optimize(pipeline)

    stats = optimizer.get_stats()

    # Should have stats
    assert "iterations" in stats
    assert "rewrites_applied" in stats
    assert "rules_tried" in stats
    assert stats["iterations"] >= 1
