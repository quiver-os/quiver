"""
Cost models for comparing execution plans.

A cost model assigns a numeric cost to morphisms, allowing the optimizer
to choose the most efficient execution plan among equivalent alternatives.
"""

from abc import ABC, abstractmethod
from typing import Optional
from quiver.core.morphism import Morphism
from quiver.core.utils import get_total_cost, get_max_latency


class CostModel(ABC):
    """
    Abstract base class for cost models.

    A cost model evaluates the "cost" of executing a morphism, which
    could be measured in:
    - Monetary cost (API calls, cloud resources)
    - Time (latency, throughput)
    - Memory usage
    - Energy consumption
    - Combined metrics

    Subclasses must implement estimate_cost().
    """

    @abstractmethod
    def estimate_cost(self, morphism: Morphism) -> float:
        """
        Estimate the cost of executing a morphism.

        Args:
            morphism: The morphism to evaluate

        Returns:
            Estimated cost (higher = more expensive)
        """
        pass

    def compare(self, m1: Morphism, m2: Morphism) -> int:
        """
        Compare two morphisms by cost.

        Args:
            m1: First morphism
            m2: Second morphism

        Returns:
            -1 if m1 < m2 (m1 is cheaper)
             0 if m1 == m2 (equal cost)
            +1 if m1 > m2 (m2 is cheaper)
        """
        cost1 = self.estimate_cost(m1)
        cost2 = self.estimate_cost(m2)

        if cost1 < cost2:
            return -1
        elif cost1 > cost2:
            return 1
        else:
            return 0

    def is_cheaper(self, m1: Morphism, m2: Morphism) -> bool:
        """
        Check if m1 is cheaper than m2.

        Args:
            m1: First morphism
            m2: Second morphism

        Returns:
            True if m1 is cheaper than m2
        """
        return self.compare(m1, m2) < 0

    def improvement(self, original: Morphism, optimized: Morphism) -> float:
        """
        Calculate the cost improvement from optimization.

        Args:
            original: Original morphism
            optimized: Optimized morphism

        Returns:
            Cost reduction (positive = improvement, negative = regression)
        """
        return self.estimate_cost(original) - self.estimate_cost(optimized)

    def improvement_percentage(self, original: Morphism, optimized: Morphism) -> float:
        """
        Calculate the percentage improvement from optimization.

        Args:
            original: Original morphism
            optimized: Optimized morphism

        Returns:
            Percentage improvement (e.g., 25.0 for 25% improvement)
        """
        original_cost = self.estimate_cost(original)
        if original_cost == 0:
            return 0.0

        improvement = self.improvement(original, optimized)
        return (improvement / original_cost) * 100.0


class DefaultCostModel(CostModel):
    """
    Default cost model that uses morphism cost annotations.

    Combines:
    - Monetary cost (from cost attribute)
    - Latency (from latency attribute)
    - Composition overhead

    The model is: total_cost = sum(costs) + latency_weight * max(latencies)
    """

    def __init__(self, latency_weight: float = 0.001):
        """
        Initialize the default cost model.

        Args:
            latency_weight: How much to weight latency relative to monetary cost
                           (default: 0.001, meaning 1000ms = $1)
        """
        self.latency_weight = latency_weight

    def estimate_cost(self, morphism: Morphism) -> float:
        """
        Estimate cost using morphism annotations.

        Args:
            morphism: The morphism to evaluate

        Returns:
            Estimated total cost
        """
        # Get monetary cost
        monetary_cost = get_total_cost(morphism)

        # Get latency
        latency = get_max_latency(morphism)

        # Combine with weights
        total = monetary_cost + (self.latency_weight * latency)

        return total


class MonetaryCostModel(CostModel):
    """
    Cost model that only considers monetary cost.

    Useful when optimizing for minimum API/cloud spending.
    """

    def estimate_cost(self, morphism: Morphism) -> float:
        """Estimate monetary cost only."""
        return get_total_cost(morphism)


class LatencyCostModel(CostModel):
    """
    Cost model that only considers latency.

    Useful when optimizing for speed/responsiveness.
    """

    def estimate_cost(self, morphism: Morphism) -> float:
        """Estimate latency only."""
        return get_max_latency(morphism)


class CompositeCostModel(CostModel):
    """
    Cost model that combines multiple metrics with custom weights.

    Allows fine-grained control over optimization objectives.

    Example:
        >>> model = CompositeCostModel(
        ...     monetary_weight=1.0,   # $1 = 1 unit
        ...     latency_weight=0.01,    # 100ms = 1 unit
        ...     memory_weight=0.0001,   # 10000 bytes = 1 unit
        ... )
    """

    def __init__(
        self,
        monetary_weight: float = 1.0,
        latency_weight: float = 0.001,
        memory_weight: float = 0.0,
        energy_weight: float = 0.0,
    ):
        """
        Initialize composite cost model.

        Args:
            monetary_weight: Weight for monetary cost
            latency_weight: Weight for latency
            memory_weight: Weight for memory usage (not yet implemented)
            energy_weight: Weight for energy consumption (not yet implemented)
        """
        self.monetary_weight = monetary_weight
        self.latency_weight = latency_weight
        self.memory_weight = memory_weight
        self.energy_weight = energy_weight

    def estimate_cost(self, morphism: Morphism) -> float:
        """
        Estimate cost using weighted combination of metrics.

        Args:
            morphism: The morphism to evaluate

        Returns:
            Weighted total cost
        """
        cost = 0.0

        # Monetary cost
        if self.monetary_weight > 0:
            cost += self.monetary_weight * get_total_cost(morphism)

        # Latency
        if self.latency_weight > 0:
            cost += self.latency_weight * get_max_latency(morphism)

        # Memory (not yet implemented)
        if self.memory_weight > 0:
            memory_usage = morphism.params.get("memory", 0.0)
            cost += self.memory_weight * memory_usage

        # Energy (not yet implemented)
        if self.energy_weight > 0:
            energy = morphism.params.get("energy", 0.0)
            cost += self.energy_weight * energy

        return cost


class UserDefinedCostModel(CostModel):
    """
    Cost model using a user-provided function.

    Allows complete customization of cost calculation.

    Example:
        >>> def my_cost_fn(morphism):
        ...     # Custom logic
        ...     return morphism.cost * 2 + morphism.latency
        >>>
        >>> model = UserDefinedCostModel(my_cost_fn)
    """

    def __init__(self, cost_fn: callable):
        """
        Initialize with custom cost function.

        Args:
            cost_fn: Function that takes a Morphism and returns a float cost
        """
        self.cost_fn = cost_fn

    def estimate_cost(self, morphism: Morphism) -> float:
        """Estimate cost using custom function."""
        return self.cost_fn(morphism)
