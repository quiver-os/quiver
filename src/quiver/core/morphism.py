"""
Core morphism abstraction for Quiver.

All operations (API calls, database queries, transforms, ML models, etc.)
are morphisms that compose via the >> operator.
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from discopy import monoidal

if TYPE_CHECKING:
    from .types import DataType

# Type variables for morphism domain and codomain
S = TypeVar("S")  # Source/Domain type
T = TypeVar("T")  # Target/Codomain type


class Morphism(monoidal.Box, ABC, Generic[S, T]):
    """
    Abstract base class for all morphisms in Quiver.

    A morphism represents a transformation from source type to target type.
    All morphisms:
    - Compose sequentially via >> operator
    - Compose in parallel via @ operator (monoidal structure)
    - Can be executed with data
    - Track effects (pure vs effectful)
    - Track resources (cost, latency)
    - Generate cache keys

    Subclasses must implement:
    - execute_impl(data): The actual transformation logic

    Examples:
        >>> class Double(Morphism[int, int]):
        ...     def execute_impl(self, data):
        ...         return data * 2
        ...
        >>> class ToString(Morphism[int, str]):
        ...     def execute_impl(self, data):
        ...         return str(data)
        ...
        >>> pipeline = Double(...) >> ToString(...)
        >>> result = pipeline.execute(5)  # "10"
    """

    # Effect tracking (Layer 3)
    is_pure: bool = True  # Override in subclasses

    # Resource tracking (Layer 4)
    default_cost: float = 0.0  # Override in subclasses
    default_latency: float = 0.0  # Override in subclasses (milliseconds)

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        cost: float | None = None,
        latency: float | None = None,
        **params: Any,
    ):
        """
        Initialize a morphism.

        Args:
            name: Morphism name (e.g., "FetchBills", "ClassifyAntiTrans")
            dom: Domain (input type)
            cod: Codomain (output type)
            cost: Resource cost (default: class default_cost)
            latency: Expected latency in ms (default: class default_latency)
            **params: Morphism-specific parameters
        """
        super().__init__(name, dom, cod)
        self.params = params
        self.cost = cost if cost is not None else self.default_cost
        self.latency = latency if latency is not None else self.default_latency

        # Execution statistics
        self._execution_count = 0
        self._cache_hits = 0

    @abstractmethod
    def execute_impl(self, data: S) -> T:
        """
        Execute the morphism on data.

        This is the core operation - must be implemented by subclasses.

        Args:
            data: Input data matching domain type

        Returns:
            Output data matching codomain type
        """
        pass

    def execute(self, data: S) -> T:
        """
        Execute the morphism with statistics tracking.

        Args:
            data: Input data

        Returns:
            Transformed data
        """
        self._execution_count += 1
        return self.execute_impl(data)

    def __call__(self, data: S) -> T:
        """Allow morphisms to be called like functions."""
        return self.execute(data)

    def cache_key(self, data: S) -> str:
        """
        Generate cache key for this morphism with given input data.

        By default, hashes morphism name, parameters, and input data.
        Override for custom cache key generation.

        Args:
            data: Input data

        Returns:
            SHA256 hash as hex string
        """
        # Serialize params
        params_str = json.dumps(self.params, sort_keys=True, default=str)

        # Serialize data
        try:
            data_str = json.dumps(data, sort_keys=True, default=str)
        except (TypeError, ValueError):
            # Fallback to string representation
            data_str = str(data)

        # Create cache key
        key_input = f"{self.name}:{params_str}:{data_str}"
        return hashlib.sha256(key_input.encode()).hexdigest()

    def stats(self) -> dict[str, Any]:
        """
        Get execution statistics.

        Returns:
            Dictionary with stats
        """
        return {
            "name": self.name,
            "executions": self._execution_count,
            "cache_hits": self._cache_hits,
            "cost": self.cost,
            "latency": self.latency,
            "is_pure": self.is_pure,
            "dom": str(self.dom),
            "cod": str(self.cod),
        }

    def __repr__(self) -> str:
        """Readable representation."""
        params_str = f"({self.params})" if self.params else ""
        pure_indicator = "⚡" if self.is_pure else "💫"
        return f"{pure_indicator} {self.name}{params_str}: {self.dom} → {self.cod}"

    def __eq__(self, other: object) -> bool:
        """Equality comparison for morphisms."""
        if not isinstance(other, Morphism):
            return NotImplemented
        return (
            self.name == other.name
            and self.dom == other.dom
            and self.cod == other.cod
            and self.params == other.params
        )

    def __hash__(self) -> int:
        """Hash for use in dicts/sets."""
        params_str = json.dumps(self.params, sort_keys=True, default=str)
        return hash((self.name, str(self.dom), str(self.cod), params_str))


class IdentityMorphism(Morphism[S, S]):
    """
    Identity morphism - returns input unchanged.

    Satisfies: f >> id = id >> f = f

    Examples:
        >>> User = DataType("User")
        >>> id_user = IdentityMorphism(User)
        >>> id_user.execute({"name": "Alice"})  # {"name": "Alice"}
    """

    is_pure = True
    default_cost = 0.0  # Zero cost - identity is mathematically free
    default_latency = 0.0  # Zero latency

    def __init__(self, type: DataType):
        """
        Create identity morphism for a type.

        Args:
            type: The type to create identity for
        """
        super().__init__(f"id_{type.name}", type, type)

    def execute_impl(self, data: S) -> S:
        """Return data unchanged."""
        return data


def identity(type: DataType) -> IdentityMorphism:
    """
    Create an identity morphism for a type.

    Convenience function.

    Args:
        type: The type

    Returns:
        Identity morphism

    Examples:
        >>> User = DataType("User")
        >>> id = identity(User)
    """
    return IdentityMorphism(type)
