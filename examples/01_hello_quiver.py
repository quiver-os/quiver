#!/usr/bin/env python3
"""
Hello Quiver: Introduction to Categorical Data Operations

This example demonstrates the core concepts of Quiver:
1. Defining types (objects in our category)
2. Creating morphisms (arrows between types)
3. Sequential composition with >>
4. Parallel composition with @ (monoidal structure)
5. Executing composed queries
"""

from quiver import Morphism, Ty, execute, identity, parallel


# =================================================================
# Step 1: Define Types (Objects in our Category)
# =================================================================

print("=" * 70)
print("HELLO QUIVER: Categorical Data Operations")
print("=" * 70)

print("\n[Step 1] Define Types (Objects in Category)")
print("-" * 70)

# Types represent the kinds of data flowing through our system
# Note: For composition to work, types must match!
Number = Ty("Number")
String = Ty("String")

print(f"   Number: {Number}")
print(f"   String: {String}")


# =================================================================
# Step 2: Create Morphisms (Arrows in our Category)
# =================================================================

print("\n[Step 2] Create Morphisms (Arrows Between Types)")
print("-" * 70)


class Double(Morphism):
    """Morphism that doubles a number."""

    is_pure = True  # No side effects

    def execute_impl(self, data):
        """Double the input number."""
        return data * 2


class AddTen(Morphism):
    """Morphism that adds 10 to a number."""

    is_pure = True

    def execute_impl(self, data):
        """Add 10 to the input number."""
        return data + 10


class ToString(Morphism):
    """Morphism that converts number to string."""

    is_pure = True

    def execute_impl(self, data):
        """Convert number to string."""
        return f"Result: {data}"


# Create morphism instances
# All number operations keep type as Number for easy composition
double = Double("double", Number, Number)
add_ten = AddTen("addTen", Number, Number)
to_string = ToString("toString", Number, String)

print(f"   {double}")
print(f"   {add_ten}")
print(f"   {to_string}")


# =================================================================
# Step 3: Sequential Composition with >>
# =================================================================

print("\n[Step 3] Sequential Composition (>>)")
print("-" * 70)

# Compose morphisms sequentially: add 10, then double, then convert to string
# This creates a new morphism: Number -> String
pipeline = add_ten >> double >> to_string

print(f"   Pipeline: {pipeline}")
print(f"   Type: {pipeline.dom} → {pipeline.cod}")

# Execute the composed morphism
input_value = 5
result = execute(pipeline, input_value)

print(f"\n   Input: {input_value}")
print(f"   (5 + 10) * 2 = {result}")


# =================================================================
# Step 4: Identity Morphism
# =================================================================

print("\n[Step 4] Identity Morphism (Category Theory Law)")
print("-" * 70)

id_number = identity(Number)
print(f"   Identity: {id_number}")

# Test: f >> id = f
result1 = execute(double, 5)
result2 = execute(double >> id_number, 5)

print(f"   double(5) = {result1}")
print(f"   (double >> id)(5) = {result2}")
print(f"   Law verified: ✓" if result1 == result2 else "   Law failed: ✗")


# =================================================================
# Step 5: Parallel Composition with @
# =================================================================

print("\n[Step 5] Parallel Composition (@) - Monoidal Structure")
print("-" * 70)


class Square(Morphism):
    """Morphism that squares a number."""

    is_pure = True

    def execute_impl(self, data):
        return data**2


square = Square("square", Number, Number)

# Create parallel composition: execute double and square in parallel
both = double @ square

print(f"   Parallel: {both}")
print(f"   Type: {both.dom} → {both.cod}")

# Note: For parallel execution, input must match tensor product structure
# For now, we demonstrate the syntax
print("\n   Parallel morphisms enable:")
print("      - Concurrent execution (when implemented)")
print("      - Resource optimization (max latency, sum cost)")
print("      - Compositional parallelism")


# =================================================================
# Step 6: Morphism Properties (Effects & Resources)
# =================================================================

print("\n[Step 6] Morphism Properties (Layers 3-4)")
print("-" * 70)


class APICall(Morphism):
    """Example: External API call (effectful)."""

    is_pure = False  # Has side effects
    default_cost = 1.0  # API credit cost
    default_latency = 200.0  # 200ms network latency

    def execute_impl(self, data):
        # In real implementation, would make HTTP request
        return {"api_result": data}


api_call = APICall("fetchData", Number, String, endpoint="/api/data")

print(f"   Pure morphism (double): {double.is_pure}, cost={double.cost}, latency={double.latency}ms")
print(f"   Effectful morphism (API): {api_call.is_pure}, cost={api_call.cost}, latency={api_call.latency}ms")

print("\n   Properties enable:")
print("      ⚡ Pure operations can be cached indefinitely")
print("      💫 Effectful operations respect execution order")
print("      💰 Cost tracking for resource budgets")
print("      ⏱️  Latency tracking for performance optimization")


# =================================================================
# Step 7: Execution Statistics
# =================================================================

print("\n[Step 7] Execution Statistics")
print("-" * 70)

# Execute morphism multiple times
for i in range(3):
    execute(double, i * 10)

stats = double.stats()
print(f"   Morphism: {stats['name']}")
print(f"   Executions: {stats['executions']}")
print(f"   Is pure: {stats['is_pure']}")
print(f"   Cost: ${stats['cost']}")
print(f"   Latency: {stats['latency']}ms")


# =================================================================
# Summary: The Power of Categorical Composition
# =================================================================

print("\n" + "=" * 70)
print("THE POWER: Everything Composes!")
print("=" * 70)
print("""
✓ Types (DataType) are objects in our category
✓ Operations (Morphism) are arrows between types
✓ Sequential composition (>>) chains operations
✓ Parallel composition (@) enables concurrency
✓ Identity morphisms satisfy category laws
✓ Type safety enforced by composition
✓ Effects and resources tracked automatically
✓ Everything composes uniformly - no special cases!

Next steps:
• Add database queries as morphisms
• Integrate REST APIs
• Use ML models and LLM prompts
• Build complex data pipelines
• Deploy visual query builder
""")

print("=" * 70)
print("Welcome to Quiver - where everything composes! 🎯")
print("=" * 70)
