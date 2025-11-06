"""
TracedMorphism: Morphisms with automatic state threading.

A TracedMorphism wraps a morphism f: X ⊗ U → Y ⊗ U and "traces out" the U component,
creating a morphism X → Y with automatic state threading through the U channel.
"""

from typing import Any, Optional
from quiver.core.morphism import Morphism
from quiver.core.types import DataType


class TracedMorphism(Morphism):
    """
    A morphism with feedback: traces (X ⊗ U) → (Y ⊗ U) to produce X → Y.

    The trace operator Tr^U_X,Y takes a morphism f: X ⊗ U → Y ⊗ U and produces
    a morphism Tr(f): X → Y by "bending the U wire back" - feeding the U output
    back as the U input.

    Mathematically, this implements the trace in a traced monoidal category.
    Practically, this provides automatic state threading.

    Attributes:
        inner: The underlying morphism (X ⊗ U) → (Y ⊗ U)
        traced_type: The type U being traced out
        state: The current state value (mutable)
        initial_state: The initial state value (for reset)

    Example:
        >>> # f: (Item, Counter) → (ProcessedItem, Counter)
        >>> f = Transform(
        ...     source=Item @ Counter,
        ...     target=ProcessedItem @ Counter,
        ...     fn=lambda item, count: (process(item), count + 1)
        ... )
        >>> # Tr(f): Item → ProcessedItem (with hidden counter)
        >>> traced_f = TracedMorphism(f, Counter, initial_state=0)
    """

    def __init__(
        self,
        name: str,
        inner: Morphism,
        traced_type: DataType,
        initial_state: Any,
        is_pure: bool | None = None,
    ):
        """
        Create a traced morphism.

        Args:
            name: Name for this traced morphism
            inner: Morphism (X ⊗ U) → (Y ⊗ U) to trace
            traced_type: The type U to trace out
            initial_state: Initial value for the state
            is_pure: Whether the traced computation is pure.
                    TracedMorphisms are now immutable (v0.1.1+), so they inherit
                    purity from the inner morphism. Defaults to inner.is_pure.

        Raises:
            ValueError: If inner morphism doesn't have tensor product structure
        """
        # Default: inherit purity from inner morphism
        if is_pure is None:
            is_pure = inner.is_pure
        # For now, we'll validate the structure at runtime
        # DisCoPy represents A @ B as a tensor product we can decompose

        self.inner = inner
        self.traced_type = traced_type
        self.state = initial_state
        self.initial_state = initial_state

        # Extract X and Y from (X ⊗ U) and (Y ⊗ U)
        # This will be implemented when we execute
        # For now, assume dom and cod are provided correctly

        # The traced morphism has type X → Y
        # We'll infer this from the inner morphism's dom/cod
        super().__init__(
            name=name,
            dom=self._extract_left(inner.dom, traced_type),
            cod=self._extract_left(inner.cod, traced_type),
            is_pure=is_pure,
            cost=inner.cost,
            latency=inner.latency,
        )

    def _extract_left(self, tensor_type: DataType, right_type: DataType) -> DataType:
        """
        Extract the left component from a tensor product A ⊗ B.

        For now, this is a simplified implementation.
        TODO: Properly handle DisCoPy tensor product structure.
        """
        # If it's a single type (not a tensor), return as-is
        if not hasattr(tensor_type, 'inside'):
            return tensor_type

        # DisCoPy represents A @ B as Ty with inside=(A, B)
        if len(tensor_type.inside) >= 2:
            # Return all but the last (which should be right_type)
            if len(tensor_type.inside) == 2:
                return tensor_type.inside[0]
            else:
                # Multiple components, return all but last
                from quiver.core.types import DataType
                result = tensor_type.inside[0]
                for t in tensor_type.inside[1:-1]:
                    result = result @ t
                return result

        return tensor_type

    def execute_impl(self, x: Any) -> Any:
        """
        Execute the traced morphism (pure, no mutation).

        Feeds the current state into the U channel, executes the inner morphism.
        Returns only the output - state is not mutated.

        For stateful iteration, use execute_stateful() which returns
        (output, new_morphism) with updated state.

        Args:
            x: Input of type X

        Returns:
            Output of type Y
        """
        # Execute inner morphism with (x, current_state)
        y, new_state = self.inner.execute((x, self.state))

        # Return only output (don't mutate state!)
        return y

    def execute_stateful(self, x: Any) -> tuple[Any, "TracedMorphism"]:
        """
        Execute and return (output, new_morphism) with updated state.

        This is the pure, functional way to thread state through
        multiple executions.

        Args:
            x: Input of type X

        Returns:
            Tuple of (output, new_morphism) where new_morphism has updated state

        Example:
            >>> traced = trace(morphism, initial_state=0)
            >>> output1, traced2 = traced.execute_stateful(input1)
            >>> output2, traced3 = traced2.execute_stateful(input2)
        """
        # Execute inner morphism with (x, current_state)
        y, new_state = self.inner.execute((x, self.state))

        # Create new morphism with updated state (immutable!)
        new_morphism = self.with_state(new_state)

        return (y, new_morphism)

    def with_state(self, new_state: Any) -> "TracedMorphism":
        """
        Create a new TracedMorphism with updated state.

        This is the pure way to "update" state - by creating a new morphism.

        Args:
            new_state: New state value

        Returns:
            New TracedMorphism with same configuration but updated state
        """
        return TracedMorphism(
            name=self.name,
            inner=self.inner,
            traced_type=self.traced_type,
            initial_state=new_state,
            is_pure=self.is_pure,
        )

    def reset(self) -> "TracedMorphism":
        """
        Create a new TracedMorphism with state reset to initial value.

        Returns:
            New TracedMorphism with reset state
        """
        return self.with_state(self.initial_state)

    def __repr__(self) -> str:
        return f"Tr^{self.traced_type.name}({self.inner})"


class IteratedMorphism(Morphism):
    """
    A morphism that iterates until a termination condition is met.

    This is a traced morphism with a stop condition, useful for:
    - Pagination (iterate until no next_cursor)
    - Convergence (iterate until change < epsilon)
    - Search (iterate until found or exhausted)

    Attributes:
        inner: The underlying morphism (X ⊗ U) → (Y ⊗ U)
        traced_type: The type U being traced out
        stop_condition: Function U → bool that returns True when iteration should stop
        max_iterations: Maximum iterations before forcing termination

    Example:
        >>> # Pagination: (Repo, Cursor) → (Issues, Cursor)
        >>> fetch_page = APICall(
        ...     source=Repo @ Cursor,
        ...     target=Issues @ Cursor,
        ...     endpoint="GET /repos/{repo}/issues"
        ... )
        >>> # Iterate until cursor is None
        >>> fetch_all = IteratedMorphism(
        ...     fetch_page,
        ...     Cursor,
        ...     initial_state=None,
        ...     stop_condition=lambda cursor: cursor is None
        ... )
    """

    def __init__(
        self,
        name: str,
        inner: Morphism,
        traced_type: DataType,
        initial_state: Any,
        stop_condition: callable,
        max_iterations: Optional[int] = None,
    ):
        """
        Create an iterated morphism.

        Args:
            name: Name for this iterated morphism
            inner: Morphism (X ⊗ U) → (Y ⊗ U) to iterate
            traced_type: The type U to trace out
            initial_state: Initial value for the state
            stop_condition: Function U → bool for termination
            max_iterations: Maximum iterations (None = unlimited)

        Raises:
            ValueError: If inner morphism doesn't have tensor product structure
        """
        self.inner = inner
        self.traced_type = traced_type
        self.initial_state = initial_state
        self.stop_condition = stop_condition
        self.max_iterations = max_iterations

        # Extract X and Y from tensor products
        input_type = self._extract_left(inner.dom, traced_type)
        output_elem_type = self._extract_left(inner.cod, traced_type)

        # For collecting results: we'll accumulate Y values
        # So the output type is a list of Y values
        super().__init__(
            name=name,
            dom=input_type,
            cod=DataType(
                f"List[{output_elem_type.name}]",
                schema={"items": list}
            ),
            is_pure=False,  # Iteration is effectful
            cost=inner.cost,  # Will be multiplied by iterations
            latency=inner.latency,  # Will be multiplied by iterations
        )

    def _extract_left(self, tensor_type: DataType, right_type: DataType) -> DataType:
        """Extract left component from tensor product (same as TracedMorphism)."""
        if not hasattr(tensor_type, 'inside'):
            return tensor_type

        if len(tensor_type.inside) >= 2:
            if len(tensor_type.inside) == 2:
                return tensor_type.inside[0]
            else:
                from quiver.core.types import DataType
                result = tensor_type.inside[0]
                for t in tensor_type.inside[1:-1]:
                    result = result @ t
                return result

        return tensor_type

    def execute_impl(self, x: Any) -> list:
        """
        Execute the iterated morphism.

        Repeatedly executes the inner morphism until the stop condition is met
        or max_iterations is reached.

        Args:
            x: Input of type X

        Returns:
            List of outputs of type Y (one per iteration)
        """
        results = []
        state = self.initial_state
        iterations = 0

        while True:
            # Check max iterations first
            if self.max_iterations is not None and iterations >= self.max_iterations:
                break

            # Execute inner morphism
            y, new_state = self.inner.execute((x, state))
            results.append(y)
            iterations += 1

            # Update state
            state = new_state

            # Check termination condition on new state (after execution)
            if self.stop_condition(state):
                break

        return results

    def __repr__(self) -> str:
        return f"Iterate^{self.traced_type.name}({self.inner})"
