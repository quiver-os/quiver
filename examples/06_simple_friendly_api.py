#!/usr/bin/env python3
"""
Simple Friendly API - No Category Theory Required!

This example shows Quiver's user-friendly API using familiar concepts:
- Composition with >> (like Unix pipes)
- Parallel execution (like Promise.all)
- Streaming (like Python generators)

Perfect for getting started - no math background needed!
"""

from quiver import DataType, Transform, Filter, execute, parallel

print("=" * 70)
print("SIMPLE FRIENDLY API - Getting Started")
print("=" * 70)

# =================================================================
# Example 1: Basic Composition (Like Unix Pipes)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 1: Composition with >>")
print("=" * 70)

print("""
Think of >> like Unix pipes:
    cat data.txt | grep "error" | wc -l

In Quiver:
    fetch_data >> filter_errors >> count
""")

# Define types
Number = DataType("Number", int)
Text = DataType("Text", str)


# Helper to create transforms from functions
def make_transform(name, dom, cod, fn):
    """Create a transform from a function."""

    class FnTransform(Transform):
        def execute_impl(self, data):
            return fn(data)

    return FnTransform(name, dom, cod)


# Create transforms
double = make_transform("double", Number, Number, lambda x: x * 2)
add_ten = make_transform("add_ten", Number, Number, lambda x: x + 10)
to_string = make_transform("to_string", Number, Text, lambda x: f"Result: {x}")

# Compose them
pipeline = double >> add_ten >> to_string

print("Pipeline: double >> add_ten >> to_string")
print(f"Input: 5")

result = execute(pipeline, 5)
print(f"Output: {result}")
print()
print("Step by step:")
print("  5 → double → 10")
print("  10 → add_ten → 20")
print("  20 → to_string → 'Result: 20'")

# =================================================================
# Example 2: Parallel Execution (Like Promise.all)
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 2: Parallel Execution")
print("=" * 70)

print("""
Think of parallel like JavaScript's Promise.all:
    await Promise.all([fetch1(), fetch2(), fetch3()])

In Quiver:
    parallel(op1, op2, op3)

Visual:
           ┌─[square]─┐
    input─┤            ├─ output
           └─[cube]───┘
    (both run at same time)
""")

# Create operations
square = make_transform("square", Number, Number, lambda x: x**2)
cube = make_transform("cube", Number, Number, lambda x: x**3)
times_ten = make_transform("times_ten", Number, Number, lambda x: x * 10)

# Run in parallel
parallel_ops = parallel(square, cube, times_ten)

print("Running 3 operations in parallel:")
print("  - square(x) = x²")
print("  - cube(x) = x³")
print("  - times_ten(x) = x * 10")
print()

input_val = 5
result = execute(parallel_ops, input_val)

print(f"Input: {input_val}")
print(f"Results: {result}")
print(f"  square({input_val}) = {input_val**2}")
print(f"  cube({input_val}) = {input_val**3}")
print(f"  times_ten({input_val}) = {input_val * 10}")

# =================================================================
# Example 3: Filtering Data
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 3: Filtering")
print("=" * 70)

print("""
Filter data like you would in Python:
    [x for x in data if x > 0 and x % 2 == 0]

In Quiver, filters compose too!
""")

# Create a list processing example
Numbers = DataType("Numbers", list)


class FilterPositive(Filter):
    """Keep only positive numbers."""

    def __init__(self):
        super().__init__(
            name="positive", dom=Numbers, cod=Numbers, predicate=lambda x: x > 0
        )

    def execute_impl(self, data):
        pred = self.params.get("predicate")
        return [x for x in data if pred(x)]


class FilterEven(Filter):
    """Keep only even numbers."""

    def __init__(self):
        super().__init__(
            name="even", dom=Numbers, cod=Numbers, predicate=lambda x: x % 2 == 0
        )

    def execute_impl(self, data):
        pred = self.params.get("predicate")
        return [x for x in data if pred(x)]


# Compose filters
filter_positive_even = FilterPositive() >> FilterEven()

print("Filter: positive numbers >> even numbers")
test_data = [-5, -2, 0, 1, 2, 3, 4, 5, 6]
print(f"Input: {test_data}")

filtered = execute(filter_positive_even, test_data)
print(f"Output: {filtered}")
print("(Only positive AND even numbers)")

# =================================================================
# Example 4: Real-World Pipeline
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 4: Real-World Data Pipeline")
print("=" * 70)

print("""
Combine everything into a realistic pipeline:
    fetch_data >> clean >> transform >> filter >> aggregate
""")

# Simulate a data processing pipeline
RawData = DataType("RawData", list)
CleanData = DataType("CleanData", list)
Aggregated = DataType("Aggregated", dict)


class CleanData(Transform):
    """Remove invalid entries."""

    def __init__(self):
        super().__init__(name="clean", dom=RawData, cod=RawData)

    def execute_impl(self, data):
        # Remove None and empty values
        return [x for x in data if x is not None and x != ""]


class NormalizeData(Transform):
    """Normalize values to 0-1 range."""

    def __init__(self):
        super().__init__(name="normalize", dom=RawData, cod=RawData)

    def execute_impl(self, data):
        if not data:
            return []
        max_val = max(data)
        min_val = min(data)
        range_val = max_val - min_val
        if range_val == 0:
            return data
        return [(x - min_val) / range_val for x in data]


class Aggregate(Transform):
    """Calculate statistics."""

    def __init__(self):
        super().__init__(name="aggregate", dom=RawData, cod=Aggregated)

    def execute_impl(self, data):
        if not data:
            return {"count": 0, "sum": 0, "avg": 0}
        return {"count": len(data), "sum": sum(data), "avg": sum(data) / len(data)}


# Build pipeline
data_pipeline = CleanData() >> NormalizeData() >> Aggregate()

print("Pipeline: clean >> normalize >> aggregate")
raw_data = [10, None, 20, "", 30, 40, 50]
print(f"Input: {raw_data}")
print()

stats = execute(data_pipeline, raw_data)
print("Output:")
print(f"  Count: {stats['count']}")
print(f"  Sum: {stats['sum']:.2f}")
print(f"  Average: {stats['avg']:.2f}")

# =================================================================
# Example 5: Composition is Powerful
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 5: Why Composition Matters")
print("=" * 70)

print("""
The magic of Quiver: everything composes!

You can build complex pipelines from simple pieces:
""")

# Show how you could build complex pipelines (conceptually)
print("Imagine building a mega-pipeline:")
print("  fetch_data >> clean >> transform >> filter >> aggregate >> visualize")
print()
print("Each piece is:")
print("  ✓ Reusable (use double in many pipelines)")
print("  ✓ Testable (test each piece independently)")
print("  ✓ Composable (connect with >>)")
print("  ✓ Type-safe (Quiver checks types match)")
print()
print("Example combinations you saw:")
print("  - double >> add_ten >> to_string")
print("  - parallel(square, cube, times_ten)")
print("  - FilterPositive() >> FilterEven()")
print("  - CleanData() >> NormalizeData() >> Aggregate()")
print()
print("Key benefits:")
print("  ✓ Reusable components")
print("  ✓ Easy to test (test each piece)")
print("  ✓ Easy to modify (swap out steps)")
print("  ✓ Type-safe (catches errors early)")
print("  ✓ Clear data flow (read top to bottom)")

# =================================================================
# Summary
# =================================================================

print("\n" + "=" * 70)
print("SUMMARY: Quiver's Friendly API")
print("=" * 70)

print("""
✅ Composition with >>
   - Like Unix pipes: command1 | command2 | command3
   - Like method chaining: data.map().filter().reduce()

✅ parallel(...ops)
   - Like Promise.all() in JavaScript
   - Like multiprocessing.Pool in Python
   - Run multiple operations concurrently

✅ Transform & Filter
   - Familiar concepts from functional programming
   - Pure functions (no side effects)
   - Easy to test and reason about

✅ Type Safety
   - Catches errors before execution
   - Clear error messages
   - Self-documenting pipelines

No category theory required! Just familiar patterns made better:
- Safer (type-checked)
- Clearer (visual data flow)
- More powerful (automatic optimization)

Next Steps:
  1. Try building your own pipelines
  2. Use real connectors (examples/05_connectors_end_to_end.py)
  3. Explore advanced features (loops, streams, optimization)

For Advanced Users:
  - All of this is built on category theory foundations
  - See examples/03_traced_categories.py for the math
  - See docs/theory/ for formal proofs
""")

print("=" * 70)
print("Welcome to Quiver - Where Everything Composes! 🎯")
print("=" * 70)
