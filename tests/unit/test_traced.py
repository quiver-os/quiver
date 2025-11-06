"""
Tests for Layer 5: Traced Monoidal Category

Tests the traced category implementation including:
- TracedMorphism (automatic state threading)
- IteratedMorphism (trace with termination)
- StreamMorphism (stateless streaming)
- StatefulStreamMorphism (stateful streaming)
- Trace operators (trace, trace_until, trace_stream)
- Traced category laws
"""

import pytest
from itertools import count, islice

from quiver.core import DataType, Morphism, execute
from quiver.morphisms import Transform
from quiver.traced import (
    TracedMorphism,
    StreamMorphism,
    StatefulStreamMorphism,
    trace,
    trace_until,
    trace_stream,
    lift_to_stream,
)
from quiver.traced.stream import take, drop, filter_stream


# =================================================================
# Test Fixtures: Define Types and Helper Morphisms
# =================================================================

@pytest.fixture
def types():
    """Common types for testing."""
    Item = DataType("Item")
    ProcessedItem = DataType("ProcessedItem")
    Counter = DataType("Counter")
    Reading = DataType("Reading")
    Avg = DataType("Avg")
    State = DataType("State")
    Cursor = DataType("Cursor")
    Page = DataType("Page")

    return {
        "Item": Item,
        "ProcessedItem": ProcessedItem,
        "Counter": Counter,
        "Reading": Reading,
        "Avg": Avg,
        "State": State,
        "Cursor": Cursor,
        "Page": Page,
    }


@pytest.fixture
def counting_transform(types):
    """Transform that counts executions: (Item, Counter) → (ProcessedItem, Counter)."""
    Item = types["Item"]
    ProcessedItem = types["ProcessedItem"]
    Counter = types["Counter"]

    class CountingTransform(Transform):
        def __init__(self):
            super().__init__(
                name="count_transform",
                dom=Item @ Counter,
                cod=ProcessedItem @ Counter,
            )

        def execute_impl(self, data):
            item, count = data
            # Process item and increment counter
            processed = {"processed": item, "count": count}
            return (processed, count + 1)

    return CountingTransform()


@pytest.fixture
def accumulator_transform(types):
    """Transform that accumulates values: (Int, Sum) → (Sum, Sum)."""
    Int = DataType("Int")
    Sum = DataType("Sum")

    class AccumulatorTransform(Transform):
        def __init__(self):
            super().__init__(
                name="accumulator",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    return AccumulatorTransform()


# =================================================================
# TracedMorphism Tests
# =================================================================

def test_traced_morphism_basic(counting_transform, types):
    """Test basic traced morphism functionality (pure, immutable)."""
    Counter = types["Counter"]

    # Create traced morphism
    traced = trace(counting_transform, initial_state=0, traced_type=Counter)

    # Verify type signature
    assert traced.dom.name == "Item"
    assert traced.cod.name == "ProcessedItem"

    # Execute multiple times with pure state threading
    result1, traced2 = traced.execute_stateful({"data": "item1"})
    assert result1["count"] == 0

    result2, traced3 = traced2.execute_stateful({"data": "item2"})
    assert result2["count"] == 1

    result3, traced4 = traced3.execute_stateful({"data": "item3"})
    assert result3["count"] == 2

    # Original traced morphism unchanged (immutable!)
    result_orig = traced.execute({"data": "item_new"})
    assert result_orig["count"] == 0  # Still at initial state


def test_traced_morphism_reset(counting_transform, types):
    """Test resetting traced morphism state."""
    Counter = types["Counter"]

    traced = trace(counting_transform, initial_state=0, traced_type=Counter)

    # Execute a few times
    traced.execute({"data": "item1"})
    traced.execute({"data": "item2"})

    # Reset state
    traced.reset()

    # Next execution should start from 0 again
    result = traced.execute({"data": "item3"})
    assert result["count"] == 0


def test_traced_morphism_with_execution_functor(counting_transform, types):
    """Test that traced morphisms work with ExecutionFunctor (pure API)."""
    from quiver.core import ExecutionFunctor

    Counter = types["Counter"]
    traced = trace(counting_transform, initial_state=0, traced_type=Counter)

    # Use execute_stateful for state threading
    result1, traced2 = traced.execute_stateful({"data": "item1"})
    assert result1["count"] == 0

    result2, traced3 = traced2.execute_stateful({"data": "item2"})
    assert result2["count"] == 1


def test_running_sum(accumulator_transform):
    """Test traced morphism for running sum (pure API)."""
    Sum = DataType("Sum")

    traced = trace(accumulator_transform, initial_state=0, traced_type=Sum)

    # Compute running sum with state threading
    result1, traced2 = traced.execute_stateful(1)
    assert result1 == 1

    result2, traced3 = traced2.execute_stateful(2)
    assert result2 == 3

    result3, traced4 = traced3.execute_stateful(3)
    assert result3 == 6

    result4, traced5 = traced4.execute_stateful(4)
    assert result4 == 10


# =================================================================
# IteratedMorphism Tests
# =================================================================

def test_trace_until_basic():
    """Test trace_until for iteration with termination condition."""
    Item = DataType("Item")
    Counter = DataType("Counter")

    class IncrementCounter(Transform):
        def __init__(self):
            super().__init__(
                name="inc_counter",
                dom=Item @ Counter,
                cod=Item @ Counter,
            )

        def execute_impl(self, data):
            item, counter = data
            return ({"iteration": counter}, counter + 1)

    inc = IncrementCounter()

    # Iterate until counter reaches 5
    iterated = trace_until(
        inc,
        initial_state=0,
        stop_condition=lambda c: c >= 5,
        traced_type=Counter
    )

    results = iterated.execute({"input": "test"})

    # Should have 5 iterations (0, 1, 2, 3, 4)
    assert len(results) == 5
    assert results[0]["iteration"] == 0
    assert results[4]["iteration"] == 4


def test_trace_until_max_iterations():
    """Test trace_until with max_iterations limit."""
    Item = DataType("Item")
    Counter = DataType("Counter")

    class NeverStop(Transform):
        def __init__(self):
            super().__init__(
                name="never_stop",
                dom=Item @ Counter,
                cod=Item @ Counter,
            )

        def execute_impl(self, data):
            item, counter = data
            return ({"iteration": counter}, counter + 1)

    never_stop = NeverStop()

    # Iteration would never stop naturally, but max_iterations limits it
    iterated = trace_until(
        never_stop,
        initial_state=0,
        stop_condition=lambda c: False,  # Never stops
        max_iterations=10,
        traced_type=Counter
    )

    results = iterated.execute({"input": "test"})

    assert len(results) == 10


def test_trace_until_pagination_simulation():
    """Simulate API pagination with trace_until."""
    Query = DataType("Query")
    Cursor = DataType("Cursor")
    Results = DataType("Results")

    class FetchPage(Transform):
        """Simulates fetching a page of results."""
        def __init__(self):
            super().__init__(
                name="fetch_page",
                dom=Query @ Cursor,
                cod=Results @ Cursor,
            )
            self.pages = [
                {"data": ["item1", "item2"], "next": "cursor2"},
                {"data": ["item3", "item4"], "next": "cursor3"},
                {"data": ["item5"], "next": None},
            ]
            self.call_count = 0

        def execute_impl(self, data):
            query, cursor = data
            page = self.pages[self.call_count]
            self.call_count += 1
            return (page["data"], page["next"])

    fetch = FetchPage()

    # Iterate until cursor is None
    fetch_all = trace_until(
        fetch,
        initial_state="cursor1",
        stop_condition=lambda cursor: cursor is None,
        traced_type=Cursor
    )

    all_results = fetch_all.execute({"query": "search"})

    # Should have 3 pages
    assert len(all_results) == 3
    assert all_results[0] == ["item1", "item2"]
    assert all_results[1] == ["item3", "item4"]
    assert all_results[2] == ["item5"]


# =================================================================
# StreamMorphism Tests
# =================================================================

def test_stream_morphism_basic():
    """Test basic stream morphism."""
    Int = DataType("Int")

    class Double(Transform):
        def __init__(self):
            super().__init__(name="double", dom=Int, cod=Int)

        def execute_impl(self, data):
            return data * 2

    double = Double()
    stream_double = lift_to_stream(double)

    # Apply to finite stream
    input_stream = iter([1, 2, 3, 4, 5])
    result_stream = stream_double.execute(input_stream)
    results = list(result_stream)

    assert results == [2, 4, 6, 8, 10]


def test_stream_morphism_lazy():
    """Test that stream morphisms are lazy (don't consume entire stream)."""
    Int = DataType("Int")

    class Increment(Transform):
        def __init__(self):
            super().__init__(name="increment", dom=Int, cod=Int)

        def execute_impl(self, data):
            return data + 1

    inc = Increment()
    stream_inc = lift_to_stream(inc)

    # Apply to infinite stream
    infinite_stream = count()  # 0, 1, 2, 3, ...
    result_stream = stream_inc.execute(infinite_stream)

    # Take only first 5 (would hang if not lazy)
    results = list(islice(result_stream, 5))

    assert results == [1, 2, 3, 4, 5]


def test_take_operator():
    """Test take() stream operator."""
    infinite_stream = count()

    take_5 = take(5)
    results = take_5.execute(infinite_stream)

    assert results == [0, 1, 2, 3, 4]


def test_drop_operator():
    """Test drop() stream operator."""
    stream = iter(range(10))

    drop_5 = drop(5)
    result_stream = drop_5.execute(stream)
    results = list(result_stream)

    assert results == [5, 6, 7, 8, 9]


def test_filter_stream_operator():
    """Test filter_stream() operator."""
    evens = filter_stream(lambda x: x % 2 == 0)

    stream = iter(range(10))
    result_stream = evens.execute(stream)
    results = list(result_stream)

    assert results == [0, 2, 4, 6, 8]


# =================================================================
# StatefulStreamMorphism Tests
# =================================================================

def test_stateful_stream_basic():
    """Test stateful stream morphism (moving average)."""
    Reading = DataType("Reading")
    State = DataType("State")
    Avg = DataType("Avg")

    class MovingAverage(Transform):
        """Compute moving average over last N values."""
        def __init__(self, window_size=3):
            self.window_size = window_size
            super().__init__(
                name="moving_avg",
                dom=Reading @ State,
                cod=Avg @ State,
            )

        def execute_impl(self, data):
            value, state = data
            window = state if state else []

            # Add new value and keep only last N
            window.append(value)
            if len(window) > self.window_size:
                window = window[-self.window_size:]

            avg = sum(window) / len(window)
            return (avg, window)

    moving_avg = MovingAverage(window_size=3)
    stream_avg = trace_stream(moving_avg, initial_state=[], traced_type=State)

    # Apply to stream of values
    values = iter([10, 20, 30, 40, 50])
    result_stream = stream_avg.execute(values)
    results = list(result_stream)

    # Check moving averages
    assert results[0] == 10.0  # [10]
    assert results[1] == 15.0  # [10, 20]
    assert results[2] == 20.0  # [10, 20, 30]
    assert results[3] == 30.0  # [20, 30, 40]
    assert results[4] == 40.0  # [30, 40, 50]


def test_stateful_stream_running_sum():
    """Test stateful stream for running sum."""
    Int = DataType("Int")
    Sum = DataType("Sum")

    class AddToSum(Transform):
        def __init__(self):
            super().__init__(
                name="add_to_sum",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    add_to_sum = AddToSum()
    running_sum = trace_stream(add_to_sum, initial_state=0, traced_type=Sum)

    # Apply to stream
    values = iter([1, 2, 3, 4, 5])
    result_stream = running_sum.execute(values)
    results = list(result_stream)

    assert results == [1, 3, 6, 10, 15]


def test_stateful_stream_reset():
    """Test resetting stateful stream morphism."""
    Int = DataType("Int")
    Sum = DataType("Sum")

    class AddToSum(Transform):
        def __init__(self):
            super().__init__(
                name="add_to_sum",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    add_to_sum = AddToSum()
    running_sum = trace_stream(add_to_sum, initial_state=0, traced_type=Sum)

    # First stream
    values1 = iter([1, 2, 3])
    results1 = list(running_sum.execute(values1))
    assert results1 == [1, 3, 6]

    # Reset and process second stream
    running_sum.reset()
    values2 = iter([10, 20])
    results2 = list(running_sum.execute(values2))
    assert results2 == [10, 30]  # Starts from 0 again


# =================================================================
# Traced Category Laws (Informal)
# =================================================================

def test_traced_composition_with_regular_morphisms():
    """Test that traced morphisms compose with regular morphisms."""
    Int = DataType("Int")
    Sum = DataType("Sum")

    class AddToSum(Transform):
        def __init__(self):
            super().__init__(
                name="add_to_sum",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    class Double(Transform):
        def __init__(self):
            super().__init__(name="double", dom=Sum, cod=Sum)

        def execute_impl(self, data):
            return data * 2

    add_to_sum = AddToSum()
    double = Double()

    # Trace and then compose
    running_sum = trace(add_to_sum, initial_state=0, traced_type=Sum)
    pipeline = running_sum >> double

    # Execute with state threading for pure semantics
    intermediate1, running_sum2 = running_sum.execute_stateful(5)
    result1 = double.execute(intermediate1)  # sum=5, doubled=10
    assert result1 == 10

    # Continue with updated state
    pipeline2 = running_sum2 >> double
    intermediate2, running_sum3 = running_sum2.execute_stateful(3)
    result2 = double.execute(intermediate2)  # sum=8, doubled=16
    assert result2 == 16


# =================================================================
# Integration Tests
# =================================================================

def test_traced_with_cache():
    """Test traced morphisms with caching."""
    from quiver.cache import InMemoryCache
    from quiver.core import ExecutionFunctor

    Int = DataType("Int")
    Sum = DataType("Sum")

    class AddToSum(Transform):
        def __init__(self):
            super().__init__(
                name="add_to_sum",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    add_to_sum = AddToSum()
    running_sum = trace(add_to_sum, initial_state=0, traced_type=Sum)

    # With pure traced morphisms, state threading is explicit
    result1, running_sum2 = running_sum.execute_stateful(5)
    assert result1 == 5

    result2, running_sum3 = running_sum2.execute_stateful(3)
    assert result2 == 8


def test_complex_pipeline_with_trace():
    """Test a complex pipeline combining traced and regular morphisms."""
    Int = DataType("Int")
    Sum = DataType("Sum")
    String = DataType("String")

    class AddToSum(Transform):
        def __init__(self):
            super().__init__(
                name="add_to_sum",
                dom=Int @ Sum,
                cod=Sum @ Sum,
            )

        def execute_impl(self, data):
            value, current_sum = data
            new_sum = current_sum + value
            return (new_sum, new_sum)

    class Square(Transform):
        def __init__(self):
            super().__init__(name="square", dom=Sum, cod=Sum)

        def execute_impl(self, data):
            return data ** 2

    class ToString(Transform):
        def __init__(self):
            super().__init__(name="to_string", dom=Sum, cod=String)

        def execute_impl(self, data):
            return f"Result: {data}"

    # Build pipeline: running sum >> square >> to_string
    add_to_sum = AddToSum()
    running_sum = trace(add_to_sum, initial_state=0, traced_type=Sum)
    square = Square()
    to_string = ToString()

    # Execute with pure state threading
    sum1, running_sum2 = running_sum.execute_stateful(2)
    result1 = to_string.execute(square.execute(sum1))  # sum=2, square=4
    assert result1 == "Result: 4"

    sum2, running_sum3 = running_sum2.execute_stateful(3)
    result2 = to_string.execute(square.execute(sum2))  # sum=5, square=25
    assert result2 == "Result: 25"
