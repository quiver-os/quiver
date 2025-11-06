#!/usr/bin/env python3
"""
Loops and Streams - User-Friendly Introduction

This example demonstrates Quiver's friendly API for:
- Loops (repeating operations with feedback)
- Streams (processing data one item at a time)
- Parallel execution (running operations concurrently)

No category theory required! Just practical patterns you already know.
"""

from quiver import DataType, Transform, execute
from quiver import Loop, repeat_until, Pipeline, stream, parallel

print("=" * 70)
print("LOOPS AND STREAMS - Beginner-Friendly Guide")
print("=" * 70)

# =================================================================
# Example 1: Simple Loop (Like a While Loop)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 1: repeat_until - Like a While Loop")
print("=" * 70)

print("""
Concept: repeat_until(condition, step)

Think of it as:
    while not condition(state):
        state = step(state)

But compositional - you can use it in pipelines!
""")

# Define types
Page = DataType("Page", dict)
AllResults = DataType("AllResults", list)


# Create a morphism that fetches one page
class FetchPage(Transform):
    """Fetch one page of results from an API."""

    def __init__(self):
        # For traced morphisms, we need X ⊗ U → Y ⊗ U
        # So dom and cod need to be tensor products
        from quiver.core import tensor
        PageState = tensor(Page, Page)
        super().__init__(name="fetch_page", dom=PageState, cod=PageState)

    def execute_impl(self, input_and_state):
        """Simulate fetching a page."""
        # Unpack input and state
        _, state = input_and_state

        current_page = state.get("page", 0)
        results_per_page = 3

        # Simulate API response
        page_results = [f"item_{current_page}_{i}" for i in range(results_per_page)]

        # Accumulate results
        all_results = state.get("results", [])
        all_results.extend(page_results)

        # Update state
        new_state = {
            "page": current_page + 1,
            "results": all_results,
            "has_more": current_page < 2,  # Stop after 3 pages
        }

        print(f"  Fetched page {current_page}: {page_results}")
        # Return (output, new_state)
        return (new_state, new_state)


# Create the loop
fetch_all_pages = repeat_until(
    condition=lambda state: not state.get("has_more", False),
    step=FetchPage(),
    initial_state={"page": 0, "results": [], "has_more": True},
    traced_type=Page,  # Type of the state being threaded
)

print("Fetching all pages with repeat_until:")
print("-" * 70)

# Execute
final_state = execute(fetch_all_pages, {"page": 0, "results": [], "has_more": True})

print("-" * 70)
print(f"\nFinal results: {len(final_state['results'])} items total")
print(f"All items: {final_state['results']}")

# =================================================================
# Example 2: Stream Processing (Like Unix Pipes)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 2: stream - Like Unix Pipes")
print("=" * 70)

print("""
Concept: stream(morphism)

Think of it as:
    cat data.txt | transform | filter | output

Process items one at a time, memory-efficiently!
""")

# Define types
Number = DataType("Number", int)


# Create simple transforms
class Double(Transform):
    """Double a number."""

    def __init__(self):
        super().__init__(name="double", dom=Number, cod=Number)

    def execute_impl(self, x):
        return x * 2


class AddTen(Transform):
    """Add 10 to a number."""

    def __init__(self):
        super().__init__(name="add_ten", dom=Number, cod=Number)

    def execute_impl(self, x):
        return x + 10


# Create morphisms
double = Double()
add_ten = AddTen()

# Compose them
transform = double >> add_ten

# Convert to stream
transform_stream = stream(transform)

print("Processing stream of numbers:")
print("  Transform: double >> add_ten")
print("  Input: [1, 2, 3, 4, 5]")
print()

# Process stream
input_data = [1, 2, 3, 4, 5]
results = []

for item in transform_stream.execute_stream(input_data):
    print(f"  {item}")
    results.append(item)

print(f"\nResults: {results}")
print("Each item processed individually (memory-efficient!)")

# =================================================================
# Example 3: Pipeline Class (Stream Processing with State)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 3: Pipeline - Stateful Stream Processing")
print("=" * 70)

print("""
Concept: Pipeline subclass

Like a generator, but compositional:
    def process_stream(items):
        for item in items:
            yield transform(item)
""")

from quiver import StatefulPipeline


class RunningSum(StatefulPipeline):
    """Calculate running sum of a stream."""

    def __init__(self):
        super().__init__(
            name="running_sum", dom=Number, cod=Number, initial_state=0, state_type=Number
        )

    def execute_impl(self, item, state):
        """Add item to running sum."""
        new_sum = state + item
        return new_sum, new_sum  # (output, new_state)


# Create pipeline
running_sum = RunningSum()

print("Calculating running sum:")
print("  Input: [1, 2, 3, 4, 5]")
print("  Output: cumulative sums")
print()

results = []
for cumsum in running_sum.execute_stream([1, 2, 3, 4, 5]):
    print(f"  {cumsum}")
    results.append(cumsum)

print(f"\nRunning sums: {results}")
print("State maintained across stream items!")

# =================================================================
# Example 4: Parallel Execution
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 4: parallel - Run Operations Concurrently")
print("=" * 70)

print("""
Concept: parallel(op1, op2, op3)

Visual:
           ┌─[operation1]─┐
    input─┤                ├─ output
           └─[operation2]─┘
    (both run at the same time)
""")

# Create operations
square = Transform("square", Number, Number, fn=lambda x: x**2)
cube = Transform("cube", Number, Number, fn=lambda x: x**3)
double = Transform("double", Number, Number, fn=lambda x: x * 2)

# Run in parallel
parallel_ops = parallel(square, cube, double)

print("Running 3 operations in parallel:")
print("  - square(x)")
print("  - cube(x)")
print("  - double(x)")
print()

# Execute
input_val = 5
result = execute(parallel_ops, input_val)

print(f"Input: {input_val}")
print(f"Results: {result}")
print("  square(5) = 25")
print("  cube(5) = 125")
print("  double(5) = 10")

# =================================================================
# Example 5: Combining Everything
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 5: Combining Loops, Streams, and Parallel")
print("=" * 70)

print("""
Real-world scenario:
1. Fetch all pages of users (loop)
2. Process each user through pipeline (stream)
3. Run multiple enrichments in parallel

All composed together with >>
""")


# Simulate user processing
class ProcessUser(Transform):
    """Process a single user."""

    def __init__(self):
        User = DataType("User", dict)
        super().__init__(name="process_user", dom=User, cod=User)

    def execute_impl(self, user):
        # Add processed flag
        user["processed"] = True
        return user


process_user = ProcessUser()
process_users_stream = stream(process_user)

print("Pipeline:")
print("  1. fetch_all_pages (loop)")
print("  2. >> extract users")
print("  3. >> process_users_stream (stream)")
print()

# For demonstration, we already have users from Example 1
users = [{"id": i, "name": f"User{i}"} for i in range(5)]

print(f"Processing {len(users)} users through stream:")
processed_count = 0
for processed_user in process_users_stream.execute_stream(users):
    processed_count += 1
    print(f"  ✓ Processed {processed_user['name']}")

print(f"\nTotal processed: {processed_count} users")

# =================================================================
# Summary
# =================================================================

print("\n" + "=" * 70)
print("SUMMARY: User-Friendly API Patterns")
print("=" * 70)

print("""
✅ repeat_until(condition, step)
   - Like a while loop
   - Use for: pagination, polling, iteration

✅ stream(morphism)
   - Like Unix pipes
   - Use for: large files, memory efficiency

✅ Pipeline / StatefulPipeline
   - Like Python generators
   - Use for: real-time processing, state accumulation

✅ parallel(op1, op2, ...)
   - Like Promise.all()
   - Use for: concurrent operations

✅ Loop class
   - Custom feedback loops
   - Use for: advanced state management

All compose with >> just like regular morphisms!

No category theory knowledge required - just familiar programming patterns
made compositional.

For Advanced Users:
  These are built on:
  - Traced monoidal categories (loops, streams)
  - Monoidal tensor products (parallel)
  - Category theory composition laws

  See examples/03_traced_categories.py for the mathematical foundations.
""")

print("=" * 70)
print("Next Steps:")
print("  - Try the examples above with your own data")
print("  - Explore examples/03_traced_categories.py for theory")
print("  - Build real pipelines with connectors (05_connectors_end_to_end.py)")
print("=" * 70)
