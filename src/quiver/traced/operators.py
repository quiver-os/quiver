"""
Trace operators: High-level API for traced monoidal categories.

This module provides the main API for working with traced categories:
- trace(): The fundamental trace operator
- trace_until(): Traced iteration with termination condition
- trace_stream(): Traced streaming for real-time processing
"""

from typing import Any, Optional, Callable
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.traced.morphism import TracedMorphism, IteratedMorphism
from quiver.traced.stream import StatefulStreamMorphism


def trace(
    morphism: Morphism,
    initial_state: Any,
    traced_type: Optional[DataType] = None,
) -> TracedMorphism:
    """
    The fundamental trace operator: Tr^U_X,Y: (X ⊗ U → Y ⊗ U) → (X → Y).

    Given a morphism f: X ⊗ U → Y ⊗ U, produces Tr(f): X → Y by "bending
    the U wire back" - feeding the U output back as the U input.

    This implements the trace in a traced monoidal category, providing
    automatic state threading.

    Args:
        morphism: Morphism (X ⊗ U) → (Y ⊗ U) to trace
        initial_state: Initial value for the traced state U
        traced_type: The type U to trace out (inferred if None)

    Returns:
        TracedMorphism X → Y with automatic state threading

    Raises:
        ValueError: If morphism doesn't have appropriate tensor structure

    Example:
        >>> # Counter: (Item, Int) → (ProcessedItem, Int)
        >>> process_and_count = Transform(
        ...     source=Item @ Int,
        ...     target=ProcessedItem @ Int,
        ...     fn=lambda item, count: (process(item), count + 1)
        ... )
        >>> # Trace: Item → ProcessedItem (counter is hidden)
        >>> traced = trace(process_and_count, initial_state=0)
        >>> result1 = traced._execute(item1)  # count=0 → count=1
        >>> result2 = traced._execute(item2)  # count=1 → count=2

    Mathematical properties:
        The trace operator satisfies:
        1. Naturality in X and Y
        2. Dinaturality in U
        3. Vanishing: Tr(σ ⊗ id_U) = id where σ is the symmetry
        4. Superposing: Tr(f ⊗ id_V) = Tr(f) ⊗ id_V
        5. Yanking: Tr(σ_U,U) = id_U

    See also:
        - TracedMorphism: The underlying implementation
        - trace_until: Trace with termination condition
        - trace_stream: Trace over streams
    """
    # Infer traced type if not provided
    if traced_type is None:
        if not hasattr(morphism.dom, 'inside') or len(morphism.dom.inside) < 2:
            raise ValueError(
                f"Cannot infer traced type from non-tensor domain {morphism.dom}. "
                f"Please provide traced_type explicitly."
            )
        # Last component is the traced type
        traced_type = morphism.dom.inside[-1]

    return TracedMorphism(
        name=f"Tr({morphism.name})",
        inner=morphism,
        traced_type=traced_type,
        initial_state=initial_state,
    )


def trace_until(
    morphism: Morphism,
    initial_state: Any,
    stop_condition: Callable[[Any], bool],
    traced_type: Optional[DataType] = None,
    max_iterations: Optional[int] = None,
) -> IteratedMorphism:
    """
    Traced iteration with termination condition.

    Like trace(), but continues iterating until a stop condition is met.
    Useful for pagination, convergence checking, and iterative algorithms.

    Args:
        morphism: Morphism (X ⊗ U) → (Y ⊗ U) to iterate
        initial_state: Initial value for the state U
        stop_condition: Function U → bool that returns True when iteration should stop
        traced_type: The type U to trace out (inferred if None)
        max_iterations: Maximum iterations before forcing termination (None = unlimited)

    Returns:
        IteratedMorphism X → List[Y] that accumulates results

    Raises:
        ValueError: If morphism doesn't have appropriate tensor structure

    Example:
        >>> # Pagination: (Repo, Cursor) → (Issues, Cursor)
        >>> fetch_page = APICall(
        ...     source=Repo @ Cursor,
        ...     target=Issues @ Cursor,
        ...     endpoint="GET /repos/{repo}/issues?cursor={cursor}"
        ... )
        >>> # Iterate until cursor is None
        >>> fetch_all = trace_until(
        ...     fetch_page,
        ...     initial_state=None,
        ...     stop_condition=lambda cursor: cursor is None
        ... )
        >>> all_issues = fetch_all._execute(repo)  # Returns List[Issues]

    Example (convergence):
        >>> # Newton's method: (f, x) → (f, x')
        >>> newton_step = Transform(
        ...     source=Function @ Float,
        ...     target=Function @ Float,
        ...     fn=lambda f, x: (f, x - f(x) / f.derivative(x))
        ... )
        >>> # Iterate until convergence
        >>> find_root = trace_until(
        ...     newton_step,
        ...     initial_state=1.0,  # Initial guess
        ...     stop_condition=lambda x: abs(f(x)) < 1e-6,
        ...     max_iterations=100
        ... )

    See also:
        - trace: Simple trace without iteration
        - IteratedMorphism: The underlying implementation
    """
    # Infer traced type if not provided
    if traced_type is None:
        if not hasattr(morphism.dom, 'inside') or len(morphism.dom.inside) < 2:
            raise ValueError(
                f"Cannot infer traced type from non-tensor domain {morphism.dom}. "
                f"Please provide traced_type explicitly."
            )
        traced_type = morphism.dom.inside[-1]

    return IteratedMorphism(
        name=f"Iterate({morphism.name})",
        inner=morphism,
        traced_type=traced_type,
        initial_state=initial_state,
        stop_condition=stop_condition,
        max_iterations=max_iterations,
    )


def trace_stream(
    morphism: Morphism,
    initial_state: Any,
    traced_type: Optional[DataType] = None,
) -> StatefulStreamMorphism:
    """
    Trace over infinite streams with state threading.

    Creates a stateful stream processor that threads state through
    an infinite stream of inputs. Useful for real-time processing,
    moving averages, and online algorithms.

    Args:
        morphism: Morphism (A ⊗ U) → (B ⊗ U) to trace
        initial_state: Initial value for the state U
        traced_type: The type U to trace out (inferred if None)

    Returns:
        StatefulStreamMorphism: Stream[A] → Stream[B] with hidden state

    Raises:
        ValueError: If morphism doesn't have appropriate tensor structure

    Example:
        >>> # Moving average: (Reading, State) → (Avg, State)
        >>> State = DataType("WindowState", schema={"values": list})
        >>> update_avg = Transform(
        ...     source=Reading @ State,
        ...     target=Avg @ State,
        ...     fn=lambda reading, state: (
        ...         {"value": mean([*state["values"], reading["temp"]])},
        ...         {"values": ([*state["values"], reading["temp"]])[-10:]}
        ...     )
        ... )
        >>> # Stream processor: Stream[Reading] → Stream[Avg]
        >>> streaming_avg = trace_stream(
        ...     update_avg,
        ...     initial_state={"values": []}
        ... )
        >>> # Apply to infinite stream
        >>> sensor_data = get_sensor_stream()  # Generator
        >>> averages = streaming_avg._execute(sensor_data)  # Lazy evaluation
        >>> for avg in averages:
        ...     print(f"Current average: {avg['value']}")

    Example (running sum):
        >>> # (x, sum) → (sum, sum + x)
        >>> add_to_sum = Transform(
        ...     source=Int @ Int,
        ...     target=Int @ Int,
        ...     fn=lambda x, s: (s + x, s + x)
        ... )
        >>> # Stream[Int] → Stream[Int]
        >>> running_sum = trace_stream(add_to_sum, initial_state=0)
        >>> result = running_sum._execute(count())  # 0, 1, 3, 6, 10, ...

    See also:
        - trace: Simple trace for single values
        - StatefulStreamMorphism: The underlying implementation
        - StreamMorphism: Stateless stream processing
    """
    # Infer traced type if not provided
    if traced_type is None:
        if not hasattr(morphism.dom, 'inside') or len(morphism.dom.inside) < 2:
            raise ValueError(
                f"Cannot infer traced type from non-tensor domain {morphism.dom}. "
                f"Please provide traced_type explicitly."
            )
        traced_type = morphism.dom.inside[-1]

    return StatefulStreamMorphism(
        name=f"StreamTr({morphism.name})",
        inner=morphism,
        traced_type=traced_type,
        initial_state=initial_state,
    )


# Convenience function for lifting morphisms to streams
def lift_to_stream(morphism: Morphism):
    """
    Lift a morphism A → B to operate on streams: Stream[A] → Stream[B].

    This is a convenience wrapper around StreamMorphism for stateless
    stream processing.

    Args:
        morphism: Morphism A → B to lift

    Returns:
        StreamMorphism: Stream[A] → Stream[B]

    Example:
        >>> increment = Transform(Int, Int, fn=lambda x: x + 1)
        >>> stream_increment = lift_to_stream(increment)
        >>> result = stream_increment.execute(count())  # 1, 2, 3, 4, ...
    """
    from quiver.traced.stream import StreamMorphism
    return StreamMorphism(name=f"Stream({morphism.name})", inner=morphism)
