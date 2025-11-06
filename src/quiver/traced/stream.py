"""
StreamMorphism: Morphisms operating on infinite/lazy streams.

A StreamMorphism lifts a regular morphism to operate on streams, enabling
compositional stream processing with lazy evaluation.
"""

from typing import Any, Iterator, Optional
from quiver.core.morphism import Morphism
from quiver.core.types import DataType


class StreamMorphism(Morphism):
    """
    A morphism operating on streams: Stream[A] → Stream[B].

    Lifts a morphism f: A → B to operate on streams, producing
    a morphism Stream[f]: Stream[A] → Stream[B] that applies f
    to each element lazily.

    Streams are represented as Python generators/iterators for lazy evaluation.

    Attributes:
        inner: The underlying morphism A → B
        buffer_size: Optional buffer size for batching

    Example:
        >>> # Regular morphism: Int → Int
        >>> increment = Transform(Int, Int, fn=lambda x: x + 1)
        >>> # Stream morphism: Stream[Int] → Stream[Int]
        >>> stream_increment = StreamMorphism(increment)
        >>> # Apply to infinite stream
        >>> result = stream_increment._execute(count())  # Lazy!
    """

    def __init__(self, name: str, inner: Morphism, buffer_size: Optional[int] = None):
        """
        Create a stream morphism.

        Args:
            name: Name for this stream morphism
            inner: Morphism A → B to lift to streams
            buffer_size: Optional buffer size for batching (not implemented yet)
        """
        self.inner = inner
        self.buffer_size = buffer_size

        # Stream[A] → Stream[B]
        super().__init__(
            name=name,
            dom=DataType(
                f"Stream[{inner.dom.name}]",
                schema={"element": inner.dom}
            ),
            cod=DataType(
                f"Stream[{inner.cod.name}]",
                schema={"element": inner.cod}
            ),
            is_pure=inner.is_pure,
            cost=0,  # Cost is per-element, not fixed
            latency=0,  # Latency is per-element, not fixed
        )

    def execute_impl(self, stream: Iterator[Any]) -> Iterator[Any]:
        """
        Execute the stream morphism.

        Lazily applies the inner morphism to each element of the stream.

        Args:
            stream: Input stream (iterator/generator)

        Yields:
            Transformed elements
        """
        for element in stream:
            yield self.inner.execute(element)

    def __repr__(self) -> str:
        return f"Stream({self.inner})"


class StatefulStreamMorphism(Morphism):
    """
    A stream morphism with state threading.

    Combines streaming with traced morphisms to create stateful stream processors.
    This is the streaming version of TracedMorphism.

    Attributes:
        inner: Morphism (A ⊗ U) → (B ⊗ U) to trace over the stream
        traced_type: The type U being traced out
        state: Current state value
        initial_state: Initial state value

    Example:
        >>> # Moving average: (Reading, State) → (Avg, State)
        >>> update_avg = Transform(
        ...     source=Reading @ State,
        ...     target=Avg @ State,
        ...     fn=lambda r, s: compute_moving_avg(r, s)
        ... )
        >>> # Stream processor: Stream[Reading] → Stream[Avg]
        >>> streaming_avg = StatefulStreamMorphism(
        ...     update_avg,
        ...     State,
        ...     initial_state={'window': []}
        ... )
    """

    def __init__(
        self,
        name: str,
        inner: Morphism,
        traced_type: DataType,
        initial_state: Any,
    ):
        """
        Create a stateful stream morphism.

        Args:
            name: Name for this stateful stream morphism
            inner: Morphism (A ⊗ U) → (B ⊗ U) to trace
            traced_type: The type U to trace out
            initial_state: Initial value for the state

        Raises:
            ValueError: If inner morphism doesn't have tensor product structure
        """
        self.inner = inner
        self.traced_type = traced_type
        self.state = initial_state
        self.initial_state = initial_state

        # Extract element types from tensor products
        input_elem_type = self._extract_left(inner.dom, traced_type)
        output_elem_type = self._extract_left(inner.cod, traced_type)

        # Stream[A] → Stream[B] (with hidden state U)
        super().__init__(
            name=name,
            dom=DataType(
                f"Stream[{input_elem_type.name}]",
                schema={"element": input_elem_type}
            ),
            cod=DataType(
                f"Stream[{output_elem_type.name}]",
                schema={"element": output_elem_type}
            ),
            is_pure=False,  # Stateful streaming is effectful
            cost=0,  # Cost is per-element
            latency=0,  # Latency is per-element
        )

    def _extract_left(self, tensor_type: DataType, right_type: DataType) -> DataType:
        """Extract left component from tensor product."""
        if not hasattr(tensor_type, 'inside'):
            return tensor_type

        if len(tensor_type.inside) >= 2:
            if len(tensor_type.inside) == 2:
                return tensor_type.inside[0]
            else:
                result = tensor_type.inside[0]
                for t in tensor_type.inside[1:-1]:
                    result = result @ t
                return result

        return tensor_type

    def execute_impl(self, stream: Iterator[Any]) -> Iterator[Any]:
        """
        Execute the stateful stream morphism.

        Lazily applies the inner morphism to each element, threading state through.

        Args:
            stream: Input stream (iterator/generator)

        Yields:
            Transformed elements (state is threaded automatically)
        """
        for element in stream:
            # Execute with current state
            result, new_state = self.inner.execute((element, self.state))

            # Update state for next iteration
            self.state = new_state

            yield result

    def reset(self) -> None:
        """
        Reset the stream processor's state to its initial value.

        Useful for reusing a stateful stream processor on multiple independent streams.
        """
        self.state = self.initial_state

    def __repr__(self) -> str:
        return f"StatefulStream^{self.traced_type.name}({self.inner})"


def take(n: int) -> Morphism:
    """
    Create a morphism that takes the first n elements from a stream.

    Args:
        n: Number of elements to take

    Returns:
        Morphism Stream[A] → List[A]

    Example:
        >>> stream = count()  # Infinite stream
        >>> first_10 = take(10)._execute(stream)  # [0, 1, 2, ..., 9]
    """
    from itertools import islice

    class TakeMorphism(Morphism):
        def __init__(self, count: int):
            self.count = count
            # We can't know the element type at construction, so use generic
            super().__init__(
                name=f"take_{count}",
                dom=DataType("Stream"),
                cod=DataType("List"),
                is_pure=True,
            )

        def execute_impl(self, stream: Iterator[Any]) -> list:
            return list(islice(stream, self.count))

        def __repr__(self) -> str:
            return f"Take({self.count})"

    return TakeMorphism(n)


def drop(n: int) -> Morphism:
    """
    Create a morphism that drops the first n elements from a stream.

    Args:
        n: Number of elements to drop

    Returns:
        Morphism Stream[A] → Stream[A]

    Example:
        >>> stream = count()  # 0, 1, 2, 3, ...
        >>> tail = drop(5)._execute(stream)  # 5, 6, 7, 8, ...
    """
    from itertools import islice

    class DropMorphism(Morphism):
        def __init__(self, count: int):
            self.count = count
            super().__init__(
                name=f"drop_{count}",
                dom=DataType("Stream"),
                cod=DataType("Stream"),
                is_pure=True,
            )

        def execute_impl(self, stream: Iterator[Any]) -> Iterator[Any]:
            # Consume first n elements
            for _ in islice(stream, self.count):
                pass
            # Yield the rest
            yield from stream

        def __repr__(self) -> str:
            return f"Drop({self.count})"

    return DropMorphism(n)


def filter_stream(predicate: callable) -> Morphism:
    """
    Create a morphism that filters a stream.

    Args:
        predicate: Function A → bool

    Returns:
        Morphism Stream[A] → Stream[A]

    Example:
        >>> evens = filter_stream(lambda x: x % 2 == 0)
        >>> result = evens._execute(count())  # 0, 2, 4, 6, ...
    """
    class FilterStreamMorphism(Morphism):
        def __init__(self, pred: callable):
            self.predicate = pred
            super().__init__(
                name="filter_stream",
                dom=DataType("Stream"),
                cod=DataType("Stream"),
                is_pure=True,
            )

        def execute_impl(self, stream: Iterator[Any]) -> Iterator[Any]:
            for element in stream:
                if self.predicate(element):
                    yield element

        def __repr__(self) -> str:
            return f"FilterStream({self.predicate})"

    return FilterStreamMorphism(predicate)
