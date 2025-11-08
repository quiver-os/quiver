"""
Cost tracking for morphisms with uncertainty.

Provides classes for tracking deterministic and uncertain costs:
- DeterministicCost: Fixed cost (backwards compatible with float)
- CostRange: Uncertain cost with min/max bounds

Cost Model:
    Costs form a monoid under addition, which means they compose cleanly
    through sequential (>>) and parallel (@) morphism composition.

Mathematical Properties:
    - Addition is associative: (a + b) + c = a + (b + c)
    - Identity exists: cost + 0 = cost
    - Addition is commutative: a + b = b + a

This enables traced monoidal categories to track costs through
complex pipeline compositions.

Examples:
    >>> # Deterministic cost
    >>> cost1 = DeterministicCost(10.0)
    >>> cost2 = DeterministicCost(5.0)
    >>> total = cost1 + cost2  # DeterministicCost(15.0)
    >>>
    >>> # Uncertain cost (e.g., LLM with variable response length)
    >>> llm_cost = CostRange(min=0.10, max=2.50)
    >>> total_cost = cost1 + llm_cost  # CostRange(10.10, 12.50)
    >>>
    >>> # Check bounds
    >>> print(f"Will cost between ${total_cost.min} and ${total_cost.max}")

Category Theory Note:
    CostRange forms a monoid under addition:
    - Identity: CostRange(0, 0)
    - Associativity: (a + b) + c = a + (b + c) ✓
    - Commutativity: a + b = b + a ✓

    This preserves the traced monoidal category structure even with
    uncertain costs.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Union


class CostEstimate(ABC):
    """
    Abstract base class for cost estimates.

    Supports both deterministic costs (fixed values) and uncertain costs
    (ranges with min/max bounds).
    """

    @abstractmethod
    def lower_bound(self) -> float:
        """Get the minimum possible cost."""
        pass

    @abstractmethod
    def upper_bound(self) -> float:
        """Get the maximum possible cost."""
        pass

    @abstractmethod
    def __add__(self, other: CostEstimate) -> CostEstimate:
        """Compose costs (monoid operation)."""
        pass

    @abstractmethod
    def __mul__(self, scalar: float) -> CostEstimate:
        """Scale cost by a factor (for batch operations)."""
        pass

    def __repr__(self) -> str:
        """String representation."""
        if self.lower_bound() == self.upper_bound():
            return f"Cost({self.lower_bound()})"
        else:
            return f"Cost({self.lower_bound()}..{self.upper_bound()})"


class DeterministicCost(CostEstimate):
    """
    Deterministic cost (fixed value).

    Used for operations with known, predictable costs.

    Examples:
        - Pure transformations (essentially free)
        - Fixed-price API calls
        - Database queries with consistent cost

    This is backwards compatible with float costs in existing code.
    """

    def __init__(self, value: float):
        """
        Create a deterministic cost.

        Args:
            value: The fixed cost value (non-negative)

        Raises:
            ValueError: If value is negative
        """
        if value < 0:
            raise ValueError(f"Cost cannot be negative, got {value}")
        self.value = value

    def lower_bound(self) -> float:
        """Return the fixed cost value."""
        return self.value

    def upper_bound(self) -> float:
        """Return the fixed cost value."""
        return self.value

    def __add__(self, other: CostEstimate) -> CostEstimate:
        """
        Add costs together.

        If both are deterministic, result is deterministic.
        If other is uncertain, result is uncertain.

        Args:
            other: Another cost estimate

        Returns:
            Combined cost estimate
        """
        if isinstance(other, DeterministicCost):
            return DeterministicCost(self.value + other.value)
        elif isinstance(other, CostRange):
            return CostRange(
                min=self.value + other.min,
                max=self.value + other.max
            )
        else:
            return NotImplemented

    def __mul__(self, scalar: float) -> DeterministicCost:
        """
        Scale cost by a factor.

        Args:
            scalar: Scaling factor (e.g., batch size)

        Returns:
            Scaled cost
        """
        return DeterministicCost(self.value * scalar)

    def __eq__(self, other: object) -> bool:
        """Equality check."""
        if isinstance(other, DeterministicCost):
            return self.value == other.value
        elif isinstance(other, (int, float)):
            return self.value == other
        return False

    def __float__(self) -> float:
        """Convert to float for backwards compatibility."""
        return self.value

    def __repr__(self) -> str:
        """String representation."""
        return f"DeterministicCost({self.value})"


class CostRange(CostEstimate):
    """
    Uncertain cost with min/max bounds.

    Used for operations with variable costs:
    - LLM calls (depend on response length)
    - API calls with variable response sizes
    - Database queries with data-dependent costs

    The actual cost is unknown until execution, but bounds can be
    estimated based on historical data or theoretical limits.

    Composition:
        When composing costs, ranges add together:
        - min_total = min_a + min_b
        - max_total = max_a + max_b

        This is pessimistic (assumes worst case compounds) but safe.

    Examples:
        >>> # LLM call with variable token usage
        >>> llm_cost = CostRange(min=0.10, max=2.50)
        >>>
        >>> # Compose with another uncertain cost
        >>> api_cost = CostRange(min=0.05, max=0.20)
        >>> total = llm_cost + api_cost
        >>> # CostRange(min=0.15, max=2.70)
        >>>
        >>> # Estimate for budgeting
        >>> print(f"Budget for worst case: ${total.upper_bound()}")
    """

    def __init__(self, min: float, max: float):
        """
        Create a cost range.

        Args:
            min: Minimum possible cost (lower bound)
            max: Maximum possible cost (upper bound)

        Raises:
            ValueError: If min < 0 or max < min
        """
        if min < 0:
            raise ValueError(f"Minimum cost cannot be negative, got {min}")
        if max < min:
            raise ValueError(f"Maximum cost ({max}) cannot be less than minimum ({min})")

        self.min = min
        self.max = max

    def lower_bound(self) -> float:
        """Return the minimum possible cost."""
        return self.min

    def upper_bound(self) -> float:
        """Return the maximum possible cost."""
        return self.max

    def expected_value(self) -> float:
        """
        Estimate expected value (midpoint).

        Returns:
            Midpoint between min and max

        Note:
            This assumes a uniform distribution, which may not be accurate.
            For better estimates, track historical data or use probabilistic
            cost models.
        """
        return (self.min + self.max) / 2

    def __add__(self, other: CostEstimate) -> CostRange:
        """
        Add cost ranges together.

        Compounding behavior:
            min_total = min_a + min_b
            max_total = max_a + max_b

        This is pessimistic (assumes worst case compounds) which is safe
        for budgeting but may overestimate total costs.

        Args:
            other: Another cost estimate

        Returns:
            Combined cost range
        """
        return CostRange(
            min=self.min + other.lower_bound(),
            max=self.max + other.upper_bound()
        )

    def __mul__(self, scalar: float) -> CostRange:
        """
        Scale cost range by a factor.

        Args:
            scalar: Scaling factor (e.g., batch size)

        Returns:
            Scaled cost range
        """
        return CostRange(
            min=self.min * scalar,
            max=self.max * scalar
        )

    def __repr__(self) -> str:
        """String representation."""
        return f"CostRange(min={self.min}, max={self.max})"

    def __str__(self) -> str:
        """User-friendly string."""
        return f"${self.min:.2f} - ${self.max:.2f}"


# Monoid identity for costs
ZERO_COST = DeterministicCost(0.0)
"""Identity element for cost composition: cost + ZERO_COST = cost"""


# Type alias for backwards compatibility
Cost = Union[float, DeterministicCost, CostRange, CostEstimate]
"""Type alias for any cost representation."""


def ensure_cost_estimate(value: Cost) -> CostEstimate:
    """
    Convert a cost value to a CostEstimate.

    Args:
        value: Cost as float, DeterministicCost, or CostRange

    Returns:
        CostEstimate instance

    Examples:
        >>> ensure_cost_estimate(10.0)
        DeterministicCost(10.0)
        >>> ensure_cost_estimate(DeterministicCost(5.0))
        DeterministicCost(5.0)
        >>> ensure_cost_estimate(CostRange(1, 10))
        CostRange(min=1, max=10)
    """
    if isinstance(value, CostEstimate):
        return value
    elif isinstance(value, (int, float)):
        return DeterministicCost(float(value))
    else:
        raise TypeError(f"Cannot convert {type(value)} to CostEstimate")
