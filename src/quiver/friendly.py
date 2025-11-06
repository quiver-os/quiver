"""
User-Friendly API for Quiver

This module provides intuitive, beginner-friendly names for Quiver's features.
All functionality is the same as the core library, but with terminology that's
easier to understand without category theory background.

Key Concepts:
- **Loop**: A morphism that feeds output back as input (like a while loop)
- **Pipeline**: Process items one at a time through steps (like Unix pipes)
- **parallel()**: Run multiple operations at the same time
- **repeat_until()**: Keep looping until a condition is met
- **Optimization**: A way to make your pipeline faster

Visual Guide:

    Loop (feedback):
        ┌─────────┐
        │ process │◄──┐
        └─────────┘   │
             │        │
             └────────┘ (state flows back)

    Pipeline (streaming):
        input ──[step1]──[step2]──[step3]── output

    parallel (concurrent):
               ┌─[operation1]─┐
        input─┤                ├─ output
               └─[operation2]─┘

    Optimization (rewrite):
        [slow_version]  ═══►  [fast_version]
        (same result, better performance)

Example:
    >>> from quiver.friendly import Loop, repeat_until, parallel
    >>>
    >>> # Fetch all pages of data
    >>> fetch_all = repeat_until(
    ...     condition=lambda state: state["has_more"] == False,
    ...     step=fetch_page
    ... )
    >>>
    >>> # Run multiple fetches at once
    >>> fetch_parallel = parallel(
    ...     fetch_users,
    ...     fetch_orders,
    ...     fetch_inventory
    ... )

For Advanced Users:
    This module is built on top of categorical abstractions:
    - Loop → TracedMorphism (traced monoidal categories)
    - repeat_until → trace_until (traced iteration)
    - parallel → monoidal tensor product (⊗)
    - Optimization → 2-morphism (bicategorical structure)

    See the theory/ documentation for mathematical foundations.
"""

from typing import Any, Callable, Optional

# Import from traced categories
from .traced import (
    IteratedMorphism,
    StatefulStreamMorphism,
    StreamMorphism,
    TracedMorphism,
    trace,
    trace_stream,
    trace_until,
)

# Import from monoidal
from .monoidal import parallel

# Import from bicategorical (when we export them)
try:
    from .bicategorical import Optimizer, TwoMorphism, optimize
except ImportError:
    # Not yet exported in main package
    Optimizer = None
    TwoMorphism = None
    optimize = None

# Import core types we'll use
from .core import DataType, Morphism

# =================================================================
# Friendly Aliases for Traced Categories
# =================================================================


class Loop(TracedMorphism):
    """
    A morphism with feedback - output flows back as input.

    Think of this like a while loop in traditional programming, but compositional.
    The morphism processes data and returns both a result and updated state.
    The state feeds back into the next iteration.

    Visual Diagram:
        ┌─────────┐
        │ process │◄──┐
        └─────────┘   │
             │        │
             └────────┘ (state loops back)

    Example:
        >>> # Counter that increments state
        >>> class Counter(Loop):
        ...     def execute_impl(self, x):
        ...         count, state = x
        ...         new_state = state + 1
        ...         return (count + 1, new_state)
        >>>
        >>> counter = Counter("counter", Int, Int, initial_state=0)
        >>> result = execute(counter, 0)  # Returns 1

    See Also:
        - repeat_until(): Loop with a stop condition
        - repeat(): Basic looping without iteration
        - Pipeline: Process streams of data

    Mathematical Note:
        This implements the trace operator from traced monoidal categories.
        For theorists: Tr^U_X,Y: (X ⊗ U → Y ⊗ U) → (X → Y)
    """

    pass


class Pipeline(StreamMorphism):
    """
    Process items one at a time through a series of steps.

    Think of this like Unix pipes (cat file.txt | grep "error" | wc -l)
    or Python generators - data flows through transformations lazily.

    Visual Diagram:
        input ──[step1]──[step2]──[step3]── output
        (items processed one at a time)

    Example:
        >>> # Process a stream of numbers
        >>> class DoubleEach(Pipeline):
        ...     def execute_impl(self, x):
        ...         return x * 2
        >>>
        >>> double = DoubleEach("double", Int, Int)
        >>> results = list(double.execute_stream([1, 2, 3, 4, 5]))
        >>> # [2, 4, 6, 8, 10]

    Use Cases:
        - Processing large files line by line
        - Handling API responses as they arrive
        - Real-time data processing
        - Memory-efficient transformations

    See Also:
        - stream(): Convert a morphism to process streams
        - Loop: For feedback/state management

    Mathematical Note:
        Built on traced monoidal categories with lazy evaluation.
    """

    pass


class StatefulPipeline(StatefulStreamMorphism):
    """
    Process items one at a time while maintaining state across items.

    Like Pipeline, but you can accumulate state as you process.
    Think of this like Array.reduce() in JavaScript, but streaming.

    Visual Diagram:
        state ──┐
                ↓
        input ──[process]── output
                ↓
        updated_state

    Example:
        >>> # Running sum
        >>> class RunningSum(StatefulPipeline):
        ...     def execute_impl(self, x, state):
        ...         new_sum = state + x
        ...         return new_sum, new_sum
        >>>
        >>> summer = RunningSum("sum", Int, Int, initial_state=0)
        >>> results = list(summer.execute_stream([1, 2, 3, 4]))
        >>> # [1, 3, 6, 10] (cumulative sums)

    See Also:
        - Pipeline: Stateless streaming
        - Loop: For explicit feedback loops
    """

    pass


# =================================================================
# Friendly Functions
# =================================================================


def repeat_until(
    condition: Callable[[Any], bool],
    step: Morphism,
    initial_state: Any = None,
    traced_type: Optional[DataType] = None,
) -> IteratedMorphism:
    """
    Keep repeating a step until a condition is met.

    Like a while loop: while not condition(state): state = step(state)
    But compositional - you can use it anywhere in a pipeline.

    Visual Diagram:
        input → [step] → check condition
                   ↑          │
                   └──────────┘ (loop back if False)
                              ↓
                           output (when True)

    Args:
        condition: Function that returns True to stop looping
        step: Morphism to execute on each iteration
        initial_state: Starting state (if needed)
        traced_type: Type of the state being threaded

    Returns:
        Morphism that loops until condition is met

    Example - Pagination:
        >>> # Fetch all pages from an API
        >>> fetch_all = repeat_until(
        ...     condition=lambda page: page.get("has_more") == False,
        ...     step=fetch_page,
        ...     initial_state={"page": 0, "has_more": True}
        ... )
        >>>
        >>> all_results = execute(fetch_all, initial_query)

    Example - Convergence:
        >>> # Iterate until values stabilize
        >>> converge = repeat_until(
        ...     condition=lambda vals: abs(vals[-1] - vals[-2]) < 0.001,
        ...     step=gradient_descent_step,
        ...     initial_state=[]
        ... )

    Use Cases:
        - API pagination
        - Iterative algorithms (gradient descent)
        - Polling until condition met
        - Game loops

    See Also:
        - repeat(): Simple looping without condition
        - Loop: For manual state management

    Mathematical Note:
        Uses trace_until from traced monoidal categories.
    """
    return trace_until(step, condition, initial_state, traced_type)


def repeat(
    morphism: Morphism,
    initial_state: Any = None,
    traced_type: Optional[DataType] = None,
) -> TracedMorphism:
    """
    Create a loop with feedback.

    Simpler than repeat_until - no stop condition.
    The morphism receives both input and state, returns output and new state.

    Args:
        morphism: Morphism that takes (input, state) and returns (output, new_state)
        initial_state: Starting state value
        traced_type: Type of the state

    Returns:
        Morphism with state threading

    Example:
        >>> # Accumulator
        >>> class Accumulate(Transform):
        ...     def execute_impl(self, input_and_state):
        ...         x, state = input_and_state
        ...         new_state = state + x
        ...         return new_state, new_state
        >>>
        >>> accumulator = repeat(Accumulate(...), initial_state=0)

    See Also:
        - repeat_until(): Loop with stop condition
        - Loop: Class-based approach
    """
    return trace(morphism, initial_state, traced_type)


def stream(morphism: Morphism) -> StreamMorphism:
    """
    Convert a regular morphism to process streams.

    Takes a morphism that works on single items and makes it work on
    streams of items (like Python generators).

    Args:
        morphism: Morphism to convert

    Returns:
        Morphism that processes streams

    Example:
        >>> # Regular morphism
        >>> double = Transform("double", Int, Int, fn=lambda x: x * 2)
        >>>
        >>> # Convert to stream
        >>> double_stream = stream(double)
        >>>
        >>> # Process multiple items
        >>> results = list(double_stream.execute_stream([1, 2, 3, 4]))
        >>> # [2, 4, 6, 8]

    Use Cases:
        - Process large files
        - Handle streaming APIs
        - Memory-efficient transformations

    See Also:
        - Pipeline: Class-based streaming
        - repeat_until(): For iteration
    """
    return trace_stream(morphism)


# =================================================================
# Friendly Aliases for Bicategorical (Optimization)
# =================================================================

if TwoMorphism is not None:

    class Optimization(TwoMorphism):
        """
        A way to make your pipeline faster while keeping the same result.

        Think of this like a compiler optimization - transforms slow code
        into fast code automatically, while preserving behavior.

        Visual Diagram:
            [slow_version]  ═══►  [fast_version]
            (same result, better performance)

        Example:
            >>> # Original: two separate filters
            >>> slow = filter(even) >> filter(positive)
            >>>
            >>> # Optimized: combined filter
            >>> fast = filter(lambda x: x % 2 == 0 and x > 0)
            >>>
            >>> # Create optimization
            >>> opt = Optimization(
            ...     source=slow,
            ...     target=fast,
            ...     name="filter_fusion",
            ...     improvement=0.5  # Cost reduction
            ... )

        Use Cases:
            - Automatic query optimization
            - Reducing API calls
            - Fusing transformations
            - Dead code elimination

        See Also:
            - optimize(): Apply optimizations automatically
            - Optimizer: Configure optimization strategies

        Mathematical Note:
            This is a 2-morphism in bicategorical structure.
            For theorists: α: f ⇒ g in a bicategory
        """

        pass

else:
    # Placeholder if bicategorical not available
    Optimization = None


# =================================================================
# Re-export for convenience
# =================================================================

__all__ = [
    # Loops and iteration
    "Loop",
    "repeat",
    "repeat_until",
    # Streaming
    "Pipeline",
    "StatefulPipeline",
    "stream",
    # Parallel execution
    "parallel",
    # Optimization (if available)
    "Optimization",
    "optimize",
]
