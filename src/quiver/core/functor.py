"""
Functor implementation for executing morphisms.

Functors interpret morphisms from the syntax category (query composition)
to the semantic category (actual execution).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable

from discopy import monoidal, python

if TYPE_CHECKING:
    from .morphism import Morphism
    from .types import DataType


class ExecutionFunctor(monoidal.Functor):
    """
    Functor that executes morphisms.

    Maps from:
    - Syntax category (monoidal diagrams of morphisms)
    To:
    - Semantic category (Python functions)

    The functor handles:
    - Type mapping (DataType → Python types)
    - Morphism execution (via execute_impl)
    - Optional caching
    - Resource tracking

    Examples:
        >>> from quiver.core import DataType, ExecutionFunctor
        >>>
        >>> # Define types
        >>> Query = DataType("Query")
        >>> Bills = DataType("Bills")
        >>>
        >>> # Create functor
        >>> functor = ExecutionFunctor()
        >>>
        >>> # Execute morphism
        >>> result = functor.execute(fetch_bills, {"state": "TX"})
    """

    def __init__(
        self,
        type_mapping: dict[str, type] | None = None,
        cache: Any | None = None,
    ):
        """
        Create an execution functor.

        Args:
            type_mapping: Maps type names to Python types
                         (e.g., {"Query": dict, "Bills": list})
                         If None, all types map to Any
            cache: Optional cache backend for memoization
        """
        self.type_mapping = type_mapping or {}
        self.cache = cache

        # Build DisCoPy functor mappings
        ob_map: dict[monoidal.Ty, python.Ty] = {}
        ar_map: dict[monoidal.Box, python.Function] = {}

        super().__init__(
            ob=ob_map,
            ar=ar_map,
            cod=monoidal.Category(python.Ty, python.Function),
        )

    def execute(self, morphism: Morphism, input_data: Any) -> Any:
        """
        Execute a morphism with input data.

        This is the main user-facing API.

        Args:
            morphism: The morphism to execute
            input_data: Input data matching morphism domain

        Returns:
            Result matching morphism codomain
        """
        # For simple morphisms, just execute directly
        if isinstance(morphism, monoidal.Box):
            return self._execute_box(morphism, input_data)

        # For composed diagrams, execute step by step
        return self._execute_diagram(morphism, input_data)

    def _execute_box(self, box: monoidal.Box, data: Any) -> Any:
        """Execute a single morphism box."""
        from .morphism import Morphism

        if not isinstance(box, Morphism):
            raise TypeError(f"Expected Morphism, got {type(box)}")

        # Check cache if available
        if self.cache is not None:
            cache_key = box.cache_key(data)
            cached = self.cache.get(cache_key)
            if cached is not None:
                box._cache_hits += 1
                return cached

        # Execute the morphism
        result = box.execute(data)

        # Store in cache if available
        if self.cache is not None:
            cache_key = box.cache_key(data)
            # Default TTL: 1 hour for effectful, infinite for pure
            ttl = None if box.is_pure else 3600
            self.cache.set(cache_key, result, ttl=ttl)

        return result

    def _execute_diagram(self, diagram: monoidal.Diagram, data: Any) -> Any:
        """
        Execute a composed diagram.

        For now, this handles sequential composition (>>).
        Parallel composition (@) will be implemented in monoidal module.
        """
        # If it's just a box, execute it
        if isinstance(diagram, monoidal.Box):
            return self._execute_box(diagram, data)

        # For composed diagrams, execute each box in sequence
        # Note: This is a simplified implementation
        # A full implementation would analyze the diagram structure
        current_data = data

        for box in diagram.boxes:
            current_data = self._execute_box(box, current_data)

        return current_data

    def get_stats(self) -> dict[str, Any]:
        """
        Get execution statistics across all morphisms.

        Returns:
            Dictionary with aggregate stats
        """
        # This would track stats across all executed morphisms
        # For now, return basic info
        stats: dict[str, Any] = {
            "cache_backend": type(self.cache).__name__ if self.cache else None,
        }

        if self.cache and hasattr(self.cache, "get_stats"):
            stats["cache_stats"] = self.cache.get_stats()

        return stats


def execute(morphism: Morphism, input_data: Any, cache: Any | None = None) -> Any:
    """
    Execute a morphism with input data.

    Convenience function that creates a functor and executes.

    Args:
        morphism: The morphism to execute
        input_data: Input data
        cache: Optional cache backend

    Returns:
        Execution result

    Examples:
        >>> from quiver import execute
        >>> result = execute(fetch >> transform, {"query": "..."})
    """
    functor = ExecutionFunctor(cache=cache)
    return functor.execute(morphism, input_data)
