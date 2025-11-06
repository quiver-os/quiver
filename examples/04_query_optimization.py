#!/usr/bin/env python3
"""
Layer 6: Bicategorical Structure - Query Optimization

This example demonstrates Quiver's query optimization capabilities:
1. Rewrite rules for optimizing morphism compositions
2. Cost models for comparing execution plans
3. Automatic optimization of pipelines
4. 2-morphisms representing equivalences

Bicategories enable equational reasoning about program transformations.
"""

from quiver import DataType, Transform, Filter, identity, execute
from quiver.bicategorical import (
    TwoMorphism,
    identity_2,
    Optimizer,
    DefaultCostModel,
    MonetaryCostModel,
    LatencyCostModel,
)

print("=" * 70)
print("LAYER 6: Query Optimization via Bicategorical Structure")
print("=" * 70)

# =================================================================
# Example 1: Understanding 2-Morphisms
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 1: 2-Morphisms (Rewrites Between Morphisms)")
print("=" * 70)

Int = DataType("Int")


class Double(Transform):
    def __init__(self):
        super().__init__(
            name="double",
            dom=Int,
            cod=Int,
            cost=1.0,
            latency=10.0,
        )

    def execute_impl(self, data):
        return data * 2


class OptimizedDouble(Transform):
    """A more efficient version of Double (hypothetical)."""

    def __init__(self):
        super().__init__(
            name="optimized_double",
            dom=Int,
            cod=Int,
            cost=0.5,  # Cheaper!
            latency=5.0,  # Faster!
        )

    def execute_impl(self, data):
        return data * 2  # Same result, better performance


double = Double()
opt_double = OptimizedDouble()

# Create a 2-morphism witnessing the equivalence
rewrite = TwoMorphism(
    source=double,
    target=opt_double,
    name="optimize_double",
    preserve_semantics=True,
    improvement=0.5,  # Cost reduction
)

print(f"\nOriginal: {double}")
print(f"Optimized: {opt_double}")
print(f"2-morphism: {rewrite}")
print(f"\nImprovement: ${rewrite.improvement:.2f} cost reduction")

# Apply the rewrite
optimized = rewrite.apply()
print(f"\nAfter applying rewrite: {optimized}")

# Identity 2-morphism
id_2morph = identity_2(double)
print(f"\nIdentity 2-morphism: {id_2morph}")

# =================================================================
# Example 2: Cost Models
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 2: Cost Models for Comparing Execution Plans")
print("=" * 70)

# Create different cost models


class ExpensiveTransform(Transform):
    def __init__(self):
        super().__init__(
            name="expensive",
            dom=Int,
            cod=Int,
            cost=5.0,
            latency=100.0,
        )

    def execute_impl(self, data):
        return data + 1


class CheapTransform(Transform):
    def __init__(self):
        super().__init__(
            name="cheap",
            dom=Int,
            cod=Int,
            cost=0.1,
            latency=5.0,
        )

    def execute_impl(self, data):
        return data + 1


expensive = ExpensiveTransform()
cheap = CheapTransform()

# Compare with different cost models
print("\n1. Monetary Cost Model (optimize for $$$):")
monetary_model = MonetaryCostModel()
print(f"   Expensive: ${monetary_model.estimate_cost(expensive):.2f}")
print(f"   Cheap: ${monetary_model.estimate_cost(cheap):.2f}")
print(f"   Is cheap better? {monetary_model.is_cheaper(cheap, expensive)}")

print("\n2. Latency Cost Model (optimize for speed):")
latency_model = LatencyCostModel()
print(f"   Expensive: {latency_model.estimate_cost(expensive):.1f}ms")
print(f"   Cheap: {latency_model.estimate_cost(cheap):.1f}ms")
print(f"   Is cheap better? {latency_model.is_cheaper(cheap, expensive)}")

print("\n3. Default Cost Model (balanced):")
default_model = DefaultCostModel(latency_weight=0.01)
print(f"   Expensive: {default_model.estimate_cost(expensive):.2f} units")
print(f"   Cheap: {default_model.estimate_cost(cheap):.2f} units")

improvement_pct = default_model.improvement_percentage(expensive, cheap)
print(f"   Improvement: {improvement_pct:.1f}%")

# =================================================================
# Example 3: Conceptual Optimization
# =================================================================

print("\n" + "=" * 70)
print("EXAMPLE 3: Conceptual Query Optimization")
print("=" * 70)

print("""
Quiver's optimizer applies rewrite rules to transform queries:

1. Filter Fusion:
   Before:  filter(even) >> filter(positive)
   After:   filter(even AND positive)
   Benefit: Single pass over data, reduced overhead

2. Transform Fusion:
   Before:  transform(double) >> transform(add_one)
   After:   transform(x => (x * 2) + 1)
   Benefit: Single pass, function call overhead eliminated

3. Identity Elimination:
   Before:  transform >> identity >> filter
   After:   transform >> filter
   Benefit: Remove no-op operations

4. Filter Pushdown:
   Before:  fetch_data >> transform >> filter
   After:   fetch_data >> filter >> transform (if commutes)
   Benefit: Process less data

The optimizer explores the space of equivalent morphisms and
chooses the one with lowest cost according to your cost model.
""")

# =================================================================
# Example 4: Optimization Strategies
# =================================================================

print("=" * 70)
print("EXAMPLE 4: Optimization Strategies")
print("=" * 70)

print("""
Quiver supports multiple optimization strategies:

1. Greedy Strategy:
   - Applies the best single rewrite at each step
   - Fast and effective for most cases
   - Terminates when no improvement possible

2. Iterative Strategy:
   - Applies all rules repeatedly until convergence
   - Thorough but may take longer
   - Good for complex pipelines

3. Exhaustive Strategy:
   - Explores all possible rewrite paths
   - Finds optimal solution (within depth limit)
   - Can be expensive - use with small pipelines

Usage:
  optimizer = Optimizer(strategy="greedy", max_iterations=100)
  optimized = optimizer.optimize(my_pipeline)

  stats = optimizer.get_stats()
  print(f"Applied {stats['rewrites_applied']} rewrites")
  print(f"Cost reduction: ${stats['total_improvement']:.2f}")
""")

# =================================================================
# Example 5: The Bicategorical Structure
# =================================================================

print("=" * 70)
print("EXAMPLE 5: The Bicategorical Structure")
print("=" * 70)

print("""
Mathematical Foundation:

A bicategory has:
- 0-cells: Types (A, B, C, ...)
- 1-cells: Morphisms f: A → B (our regular morphisms)
- 2-cells: 2-morphisms α: f ⇒ g (rewrites/optimizations)

Composition:
- Horizontal: f >> g (compose morphisms)
- Vertical: α • β (compose 2-morphisms)

Laws:
- Identity: id_f: f ⇒ f for each morphism f
- Associativity: (α • β) • γ = α • (β • γ)
- Interchange: (α ⊗ γ) • (β ⊗ δ) = (α • β) ⊗ (γ • δ)

This mathematical structure ensures that optimizations:
✓ Preserve semantics (if marked as semantic)
✓ Compose correctly
✓ Satisfy equational laws
✓ Enable automated reasoning

The bicategorical structure is what allows Quiver to automatically
optimize queries while maintaining correctness guarantees.
""")

# =================================================================
# Example 6: Real-World Benefits
# =================================================================

print("=" * 70)
print("EXAMPLE 6: Real-World Benefits")
print("=" * 70)

print("""
Query optimization provides tangible benefits:

1. Cost Savings:
   - Fewer API calls = lower bills
   - Fused operations = reduced overhead
   - Filter pushdown = less data processing

2. Performance:
   - Lower latency through fusion
   - Parallel execution opportunities
   - Dead code elimination

3. Maintainability:
   - Write code naturally, let optimizer handle efficiency
   - Compose small pieces, get optimized whole
   - Refactor without performance regressions

4. Correctness:
   - Semantic preservation guarantees
   - Type safety maintained
   - Equational reasoning

Example scenario:
  Original:  fetch_users() >> filter(active) >> filter(premium) >> transform(format)
  Optimized: fetch_users() >> filter(active AND premium) >> transform(format)

  Savings: 50% reduction in filter passes
  Result: Same data, half the cost
""")

# =================================================================
# Summary
# =================================================================

print("\n" + "=" * 70)
print("SUMMARY: The Power of Bicategorical Structure")
print("=" * 70)

print("""
✓ 2-morphisms represent transformations between morphisms
✓ Rewrite rules encode optimization patterns
✓ Cost models guide optimization decisions
✓ Optimizer finds efficient execution plans automatically
✓ Mathematical foundation ensures correctness

Layers 1-6 Complete:
✅ Layer 1: Base Category (composition, identity)
✅ Layer 2: Monoidal Structure (parallel composition)
✅ Layer 3: Effects (pure vs effectful tracking)
✅ Layer 4: Resources (cost and latency annotations)
✅ Layer 5: Traced (feedback loops and streaming)
✅ Layer 6: Bicategorical (query optimization)

Quiver now provides a complete categorical framework for
data operations, from basic composition to advanced optimization!

Next steps:
• Fine-tune rewrite rules for your domain
• Create custom cost models for your metrics
• Integrate optimization into your pipelines
• Build domain-specific optimizations
• Explore advanced bicategorical structures
""")

print("=" * 70)
print("Welcome to Layer 6: Where queries optimize themselves! ⚡")
print("=" * 70)
