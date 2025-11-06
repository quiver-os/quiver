#!/usr/bin/env python3
"""
Layer 5: Traced Monoidal Categories

This example demonstrates Quiver's traced category features:
1. Automatic state threading with trace()
2. Iterative operations with trace_until()
3. Stream processing with trace_stream()
4. Composing traced and regular morphisms
5. Real-world use cases: counters, pagination, moving averages

Traced categories enable feedback loops and stateful computations
in a compositional way.
"""

from itertools import count, islice

from quiver import DataType, Transform, execute
from quiver.traced import trace, trace_until, trace_stream, lift_to_stream


# =================================================================
# Example 1: Basic State Threading (Running Counter)
# =================================================================

print("=" * 70)
print("EXAMPLE 1: Basic State Threading (Running Counter)")
print("=" * 70)

# Define types
Item = DataType("Item")
ProcessedItem = DataType("ProcessedItem")
Counter = DataType("Counter")


# Define a morphism that takes (Item, Counter) and returns (ProcessedItem, Counter)
class CountingTransform(Transform):
    """Transform that counts how many items it has processed."""

    def __init__(self):
        super().__init__(
            name="counting_transform",
            dom=Item @ Counter,  # Input: (Item, Counter)
            cod=ProcessedItem @ Counter,  # Output: (ProcessedItem, Counter)
        )

    def execute_impl(self, data):
        item, counter = data
        # Process the item
        processed = {
            "original": item,
            "processed_at_count": counter,
            "doubled": item.get("value", 0) * 2,
        }
        # Increment counter
        return (processed, counter + 1)


# Create the morphism
counting_transform = CountingTransform()

# Trace it: hides the counter state, threading it automatically
traced_counter = trace(
    counting_transform, initial_state=0, traced_type=Counter
)

print(f"\nOriginal morphism: {Item @ Counter} → {ProcessedItem @ Counter}")
print(f"Traced morphism: {traced_counter.dom} → {traced_counter.cod}")
print("\nExecuting with automatic state threading:")

# Now we can call it with just Item (no counter needed!)
result1 = traced_counter.execute({"value": 10})
print(f"  Item 1: {result1}")

result2 = traced_counter.execute({"value": 20})
print(f"  Item 2: {result2}")

result3 = traced_counter.execute({"value": 30})
print(f"  Item 3: {result3}")

print("\n✓ State (counter) is automatically threaded through each execution!")


# =================================================================
# Example 2: Running Sum (Accumulator Pattern)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 2: Running Sum (Accumulator Pattern)")
print("=" * 70)

Int = DataType("Int")
Sum = DataType("Sum")


class Accumulator(Transform):
    """Accumulates a running sum."""

    def __init__(self):
        super().__init__(
            name="accumulator",
            dom=Int @ Sum,
            cod=Sum @ Sum,
        )

    def execute_impl(self, data):
        value, current_sum = data
        new_sum = current_sum + value
        # Return the new sum as both output and new state
        return (new_sum, new_sum)


accumulator = Accumulator()
running_sum = trace(accumulator, initial_state=0, traced_type=Sum)

print("\nComputing running sum:")
values = [1, 2, 3, 4, 5]
for val in values:
    result = running_sum.execute(val)
    print(f"  Add {val} → Sum = {result}")

print("\n✓ Each execution updates the hidden sum state!")


# =================================================================
# Example 3: Pagination with trace_until()
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 3: API Pagination with trace_until()")
print("=" * 70)

Query = DataType("Query")
Cursor = DataType("Cursor")
Results = DataType("Results")


class FetchPage(Transform):
    """Simulates fetching a page from a paginated API."""

    def __init__(self):
        super().__init__(
            name="fetch_page",
            dom=Query @ Cursor,
            cod=Results @ Cursor,
        )
        # Simulated API pages
        self.pages = {
            "page1": {"data": ["issue-1", "issue-2", "issue-3"], "next": "page2"},
            "page2": {"data": ["issue-4", "issue-5"], "next": "page3"},
            "page3": {"data": ["issue-6"], "next": None},  # Last page
        }

    def execute_impl(self, data):
        query, cursor = data
        print(f"    Fetching cursor={cursor}...")

        # Fetch the page
        if cursor is None:
            cursor = "page1"  # Start from first page

        page = self.pages.get(cursor, {"data": [], "next": None})

        return (page["data"], page["next"])


fetch_page = FetchPage()

# Use trace_until to automatically paginate until cursor is None
fetch_all = trace_until(
    fetch_page,
    initial_state=None,
    stop_condition=lambda cursor: cursor is None,
    traced_type=Cursor,
)

print("\nFetching all pages:")
query = {"repo": "quiver", "status": "open"}
all_results = fetch_all.execute(query)

print(f"\nCollected {len(all_results)} pages:")
for i, page_results in enumerate(all_results, 1):
    print(f"  Page {i}: {page_results}")

print("\n✓ trace_until() automatically handles pagination loop!")


# =================================================================
# Example 4: Stream Processing (Moving Average)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 4: Stream Processing (Moving Average)")
print("=" * 70)

Reading = DataType("Reading")
State = DataType("State")
Avg = DataType("Avg")


class MovingAverage(Transform):
    """Compute moving average over a window."""

    def __init__(self, window_size=3):
        self.window_size = window_size
        super().__init__(
            name=f"moving_avg_{window_size}",
            dom=Reading @ State,
            cod=Avg @ State,
        )

    def execute_impl(self, data):
        value, state = data
        window = state if state else []

        # Add new value and maintain window size
        window.append(value)
        if len(window) > self.window_size:
            window = window[-self.window_size :]

        # Compute average
        avg = sum(window) / len(window)

        return (avg, window)


moving_avg = MovingAverage(window_size=3)
stream_avg = trace_stream(moving_avg, initial_state=[], traced_type=State)

print("\nProcessing stream of sensor readings (window=3):")
sensor_readings = [10, 20, 30, 40, 50, 60]

# Convert to iterator (simulates real stream)
reading_stream = iter(sensor_readings)

# Process stream (returns generator)
avg_stream = stream_avg.execute(reading_stream)

# Consume the stream
for i, (reading, avg) in enumerate(zip(sensor_readings, avg_stream), 1):
    print(f"  Reading {i}: {reading:>2} → Moving Avg: {avg:.2f}")

print("\n✓ trace_stream() creates a stateful stream processor!")


# =================================================================
# Example 5: Composing Traced and Regular Morphisms
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 5: Composing Traced with Regular Morphisms")
print("=" * 70)


class Square(Transform):
    """Square a number."""

    def __init__(self):
        super().__init__(name="square", dom=Sum, cod=Sum)

    def execute_impl(self, data):
        return data**2


class ToString(Transform):
    """Convert to string."""

    def __init__(self):
        String = DataType("String")
        super().__init__(name="to_string", dom=Sum, cod=String)

    def execute_impl(self, data):
        return f"Result: {data}"


# Build pipeline: running_sum >> square >> to_string
accumulator = Accumulator()
running_sum = trace(accumulator, initial_state=0, traced_type=Sum)
square = Square()
to_string = ToString()

pipeline = running_sum >> square >> to_string

print("\nPipeline: trace(accumulator) >> square >> to_string")
print("\nExecuting pipeline:")

values = [1, 2, 3, 4]
for val in values:
    result = execute(pipeline, val)
    print(f"  Input {val} → {result}")
    # 1: sum=1, square=1, "Result: 1"
    # 2: sum=3, square=9, "Result: 9"
    # 3: sum=6, square=36, "Result: 36"
    # 4: sum=10, square=100, "Result: 100"

print("\n✓ Traced morphisms compose seamlessly with regular morphisms!")


# =================================================================
# Example 6: Stateless Stream Processing
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 6: Stateless Stream Processing")
print("=" * 70)


class Double(Transform):
    """Double a number."""

    def __init__(self):
        super().__init__(name="double", dom=Int, cod=Int)

    def execute_impl(self, data):
        return data * 2


double = Double()
stream_double = lift_to_stream(double)

print("\nProcessing infinite stream (taking first 10):")
infinite_numbers = count(1)  # 1, 2, 3, 4, ...
doubled_stream = stream_double.execute(infinite_numbers)

# Take first 10 (lazy evaluation!)
first_10 = list(islice(doubled_stream, 10))
print(f"  First 10 doubled: {first_10}")

print("\n✓ Stream morphisms are lazy - infinite streams work!")


# =================================================================
# Example 7: Resetting State
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 7: Resetting Traced State")
print("=" * 70)

# Reuse the running sum from earlier
accumulator = Accumulator()
running_sum = trace(accumulator, initial_state=0, traced_type=Sum)

print("\nFirst batch:")
for val in [5, 10, 15]:
    result = running_sum.execute(val)
    print(f"  Add {val} → Sum = {result}")

print("\nResetting state...")
running_sum.reset()

print("\nSecond batch (after reset):")
for val in [100, 200]:
    result = running_sum.execute(val)
    print(f"  Add {val} → Sum = {result}")

print("\n✓ Traced morphisms can be reset for independent runs!")


# =================================================================
# Summary: The Power of Traced Categories
# =================================================================

print("\n" + "=" * 70)
print("THE POWER: Feedback and State Made Compositional!")
print("=" * 70)
print(
    """
✓ trace(): Automatic state threading
  - Hide state details from users
  - State management is compositional
  - Cleaner than manual threading

✓ trace_until(): Compositional iteration
  - Pagination, convergence, search
  - Termination conditions built-in
  - No explicit loops needed

✓ trace_stream(): Stateful stream processing
  - Moving averages, running sums
  - Real-time data pipelines
  - Lazy evaluation for efficiency

✓ Composition: Traced + Regular morphisms
  - Everything composes via >>
  - Type-safe throughout
  - Mathematical guarantees

Mathematical foundation:
- Traced monoidal categories
- Same math as quantum mechanics partial trace
- Satisfies categorical laws (naturality, dinaturality, vanishing, yanking)

Next steps:
• Build complex stateful pipelines
• Implement convergence algorithms
• Create real-time monitoring systems
• Combine with Layer 6 for optimization
"""
)

print("=" * 70)
print("Welcome to Layer 5: Where feedback loops are first-class! 🔄")
print("=" * 70)
