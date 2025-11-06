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
        debug: bool = False,
    ):
        """
        Create an execution functor.

        Args:
            type_mapping: Maps type names to Python types
                         (e.g., {"Query": dict, "Bills": list})
                         If None, all types map to Any
            cache: Optional cache backend for memoization
            debug: If True, print execution trace
        """
        self.type_mapping = type_mapping or {}
        self.cache = cache
        self.debug = debug
        self._step_count = 0  # Track execution steps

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

        # Debug output: show what we're executing
        if self.debug:
            self._step_count += 1
            print(f"[DEBUG] Step {self._step_count}: {box.name} ({box.dom.name} → {box.cod.name})")
            print(f"[DEBUG]   Input: {self._format_debug_value(data)}")

        # Check cache if available
        cache_hit = False
        if self.cache is not None:
            cache_key = box.cache_key(data)
            cached = self.cache.get(cache_key)
            if cached is not None:
                box._cache_hits += 1
                cache_hit = True
                result = cached

        # Execute the morphism if not cached
        if not cache_hit:
            try:
                result = box.execute(data)
            except Exception as e:
                # Debug output: show error
                if self.debug:
                    print(f"[DEBUG]   ❌ Error: {type(e).__name__}: {e}")
                raise

        # Debug output: show result
        if self.debug:
            if cache_hit:
                print(f"[DEBUG]   💾 Cache hit")
            print(f"[DEBUG]   Output: {self._format_debug_value(result)}")

        # Store in cache if available
        if self.cache is not None and not cache_hit:
            cache_key = box.cache_key(data)
            # Default TTL: 1 hour for effectful, infinite for pure
            from ..effects import Effect
            ttl = None if box.effects == Effect.PURE else 3600
            self.cache.set(cache_key, result, ttl=ttl)

        return result

    def _format_debug_value(self, value: Any, max_len: int = 100) -> str:
        """Format a value for debug output."""
        # Convert to string
        value_str = repr(value)

        # Truncate if too long
        if len(value_str) > max_len:
            value_str = value_str[:max_len] + "..."

        return value_str

    def _execute_diagram(self, diagram: monoidal.Diagram, data: Any) -> Any:
        """
        Execute a composed diagram.

        Handles both sequential (>>) and parallel (@) composition by analyzing
        the diagram structure layer by layer.
        """
        # If it's just a box, execute it
        if isinstance(diagram, monoidal.Box):
            return self._execute_box(diagram, data)

        # Group boxes into layers based on diagram structure
        # DisCoPy diagrams are executed layer by layer
        layers = self._extract_layers(diagram)

        # Execute each layer in sequence
        current_data = data
        for layer_boxes, layer_offsets in layers:
            current_data = self._execute_layer(
                layer_boxes, layer_offsets, current_data, diagram.dom.inside
            )

        return current_data

    def _extract_layers(
        self, diagram: monoidal.Diagram
    ) -> list[tuple[list[monoidal.Box], list[int]]]:
        """
        Extract layers from a DisCoPy diagram.

        Each layer contains boxes that execute in parallel at the same depth.

        Returns:
            List of (boxes, offsets) tuples, one per layer
        """
        if not diagram.boxes:
            return []

        layers = []
        current_layer_boxes = []
        current_layer_offsets = []
        current_depth = 0

        # Track position in the diagram
        for i, (box, offset) in enumerate(zip(diagram.boxes, diagram.offsets)):
            # Determine if this box starts a new layer
            # Boxes in the same layer have compatible offsets for parallel execution
            if i == 0:
                # First box always starts first layer
                current_layer_boxes.append(box)
                current_layer_offsets.append(offset)
            else:
                # Check if this box can be in the same layer as previous boxes
                prev_box = diagram.boxes[i - 1]
                prev_offset = diagram.offsets[i - 1]

                # If offset increases and doesn't overlap with prev box's output,
                # it's parallel (same layer)
                # If offset is same or overlaps, it's sequential (new layer)
                prev_cod_width = len(prev_box.cod)

                if offset >= prev_offset + prev_cod_width:
                    # Parallel - add to current layer
                    current_layer_boxes.append(box)
                    current_layer_offsets.append(offset)
                else:
                    # Sequential - start new layer
                    layers.append((current_layer_boxes, current_layer_offsets))
                    current_layer_boxes = [box]
                    current_layer_offsets = [offset]

        # Don't forget the last layer
        if current_layer_boxes:
            layers.append((current_layer_boxes, current_layer_offsets))

        return layers

    def _execute_layer(
        self,
        boxes: list[monoidal.Box],
        offsets: list[int],
        data: Any,
        dom_width: list,
    ) -> Any:
        """
        Execute a single layer of boxes.

        If layer has multiple boxes, they execute in parallel on different
        parts of the input tuple.

        Args:
            boxes: Boxes to execute in this layer
            offsets: Offset of each box in the tensor product
            data: Input data (may be tuple for tensor types)
            dom_width: Width of each type in domain

        Returns:
            Output data (tuple if multiple boxes)
        """
        if len(boxes) == 1:
            # Single box - just execute it
            return self._execute_box(boxes[0], data)

        # Multiple boxes in parallel
        # Convert data to tuple if needed
        if not isinstance(data, tuple):
            data_tuple = (data,)
        else:
            data_tuple = data

        # Execute each box with its portion of the input
        results = []
        for box, offset in zip(boxes, offsets):
            # Extract the data for this box based on offset
            box_dom_width = len(box.dom)

            # Get the slice of data for this box
            box_data = data_tuple[offset : offset + box_dom_width]

            # If box expects single input, unpack tuple
            if box_dom_width == 1 and len(box_data) == 1:
                box_data = box_data[0]

            # Execute box
            result = self._execute_box(box, box_data)

            # Ensure result is iterable for merging
            if not isinstance(result, tuple):
                result = (result,)

            results.extend(result)

        # Return as tuple if multiple results
        return tuple(results) if len(results) > 1 else results[0]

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


def execute(
    morphism: Morphism, input_data: Any, cache: Any | None = None, debug: bool = False
) -> Any:
    """
    Execute a morphism with input data.

    Convenience function that creates a functor and executes.

    Args:
        morphism: The morphism to execute
        input_data: Input data
        cache: Optional cache backend
        debug: If True, print execution trace showing each step

    Returns:
        Execution result

    Examples:
        >>> from quiver import execute
        >>> result = execute(fetch >> transform, {"query": "..."})
        >>>
        >>> # Debug mode - shows execution trace
        >>> result = execute(pipeline, data, debug=True)
        [DEBUG] Executing: fetch_data (Query → Data)
        [DEBUG]   Input: {"query": "..."}
        [DEBUG]   Output: {"results": [...]}
        [DEBUG] Executing: transform (Data → Result)
        [DEBUG]   Input: {"results": [...]}
        [DEBUG]   Output: [...]
    """
    functor = ExecutionFunctor(cache=cache, debug=debug)
    return functor.execute(morphism, input_data)
