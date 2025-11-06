"""
Optimizer for finding optimal execution plans.

The optimizer applies rewrite rules to transform morphisms into
more efficient equivalent forms.
"""

from typing import List, Optional, Set, Tuple
from quiver.core.morphism import Morphism
from quiver.bicategorical.rewrite import RewriteRule, RewriteRuleRegistry, get_global_registry
from quiver.bicategorical.two_morphism import TwoMorphism
from quiver.bicategorical.cost import CostModel, DefaultCostModel


class Optimizer:
    """
    Query optimizer that applies rewrite rules to find efficient execution plans.

    The optimizer uses a cost model to guide the search through the space
    of equivalent morphisms.

    Strategies:
    - Greedy: Apply the best single rewrite repeatedly
    - Exhaustive: Try all possible rewrites (up to a limit)
    - Iterative: Apply rewrites until no improvement

    Example:
        >>> from quiver.bicategorical import Optimizer
        >>> optimizer = Optimizer(strategy="greedy", max_iterations=10)
        >>> optimized = optimizer.optimize(my_morphism)
    """

    def __init__(
        self,
        strategy: str = "greedy",
        cost_model: Optional[CostModel] = None,
        registry: Optional[RewriteRuleRegistry] = None,
        max_iterations: int = 100,
        min_improvement: float = 0.001,
    ):
        """
        Initialize the optimizer.

        Args:
            strategy: Optimization strategy ("greedy", "exhaustive", "iterative")
            cost_model: Cost model for comparing plans (default: DefaultCostModel)
            registry: Rewrite rule registry (default: global registry)
            max_iterations: Maximum optimization iterations
            min_improvement: Minimum cost improvement to continue (for iterative)
        """
        self.strategy = strategy
        self.cost_model = cost_model or DefaultCostModel()
        self.registry = registry or get_global_registry()
        self.max_iterations = max_iterations
        self.min_improvement = min_improvement

        # Statistics
        self.stats = {
            "iterations": 0,
            "rewrites_applied": 0,
            "rules_tried": 0,
            "total_improvement": 0.0,
        }

    def optimize(self, morphism: Morphism) -> Morphism:
        """
        Optimize a morphism to find an efficient execution plan.

        Args:
            morphism: The morphism to optimize

        Returns:
            Optimized morphism

        Example:
            >>> # Create a pipeline with redundancies
            >>> pipeline = transform1 >> transform2 >> identity >> filter1 >> filter2
            >>>
            >>> # Optimize
            >>> optimized = optimizer.optimize(pipeline)
            >>> # Result: fused_transform >> fused_filter (identity eliminated)
        """
        # Reset statistics
        self.stats = {
            "iterations": 0,
            "rewrites_applied": 0,
            "rules_tried": 0,
            "total_improvement": 0.0,
        }

        if self.strategy == "greedy":
            return self._optimize_greedy(morphism)
        elif self.strategy == "exhaustive":
            return self._optimize_exhaustive(morphism)
        elif self.strategy == "iterative":
            return self._optimize_iterative(morphism)
        else:
            raise ValueError(f"Unknown strategy: {self.strategy}")

    def _optimize_greedy(self, morphism: Morphism) -> Morphism:
        """
        Greedy optimization: repeatedly apply the best single rewrite.

        At each step, tries all applicable rules and chooses the one
        with the highest cost improvement.
        """
        current = morphism
        original_cost = self.cost_model.estimate_cost(current)

        for iteration in range(self.max_iterations):
            self.stats["iterations"] += 1

            # Find all applicable rewrites
            rewrites = self.registry.apply_all(current)
            self.stats["rules_tried"] += len(rewrites)

            if not rewrites:
                # No more rewrites available
                break

            # Choose the rewrite with the best improvement
            best_rewrite = max(
                rewrites,
                key=lambda r: self.cost_model.improvement(r.source, r.target)
            )

            improvement = self.cost_model.improvement(best_rewrite.source, best_rewrite.target)

            # Accept rewrites with improvement >= 0 (including simplifications with 0 cost reduction)
            # Exception: identity_elimination and other simplifications are always beneficial
            # even if cost improvement is 0, because they reduce graph complexity
            is_simplification = best_rewrite.name in ("identity_elimination", "constant_folding")

            if improvement < 0 and not is_simplification:
                # Would make things worse
                break

            if improvement == 0 and not is_simplification:
                # No improvement and not a graph simplification
                break

            # Apply the best rewrite
            current = best_rewrite.target
            self.stats["rewrites_applied"] += 1
            self.stats["total_improvement"] += improvement

        final_cost = self.cost_model.estimate_cost(current)
        self.stats["cost_reduction"] = original_cost - final_cost

        return current

    def _optimize_exhaustive(self, morphism: Morphism) -> Morphism:
        """
        Exhaustive optimization: explore all rewrite paths (breadth-first).

        Explores the space of equivalent morphisms up to a maximum depth,
        returning the lowest-cost variant found.

        Warning: Can be exponentially expensive! Use with small max_iterations.
        """
        original_cost = self.cost_model.estimate_cost(morphism)

        # Breadth-first search through rewrite space
        frontier = [(morphism, [])]  # (morphism, rewrite_path)
        visited: Set[str] = set()
        best = morphism
        best_cost = original_cost

        for iteration in range(self.max_iterations):
            if not frontier:
                break

            self.stats["iterations"] += 1

            # Explore next level
            next_frontier = []

            for current, path in frontier:
                # Get a hashable key for visited set
                key = self._morphism_key(current)
                if key in visited:
                    continue
                visited.add(key)

                # Try all rewrites
                rewrites = self.registry.apply_all(current)
                self.stats["rules_tried"] += len(rewrites)

                for rewrite in rewrites:
                    new_morphism = rewrite.target
                    new_cost = self.cost_model.estimate_cost(new_morphism)

                    # Track best
                    if new_cost < best_cost:
                        best = new_morphism
                        best_cost = new_cost
                        self.stats["rewrites_applied"] += 1

                    # Add to frontier
                    new_path = path + [rewrite]
                    next_frontier.append((new_morphism, new_path))

            frontier = next_frontier

        self.stats["total_improvement"] = original_cost - best_cost
        return best

    def _optimize_iterative(self, morphism: Morphism) -> Morphism:
        """
        Iterative optimization: apply all rules until convergence.

        Repeatedly applies all applicable rules until no significant
        improvement is achieved.
        """
        current = morphism
        original_cost = self.cost_model.estimate_cost(current)

        for iteration in range(self.max_iterations):
            self.stats["iterations"] += 1

            improved = False

            # Try all rules in order
            for rule in self.registry.list_rules():
                rewrite = rule.rewrite(current)
                self.stats["rules_tried"] += 1

                if rewrite is not None:
                    improvement = self.cost_model.improvement(rewrite.source, rewrite.target)

                    if improvement >= self.min_improvement:
                        current = rewrite.target
                        self.stats["rewrites_applied"] += 1
                        self.stats["total_improvement"] += improvement
                        improved = True

            if not improved:
                # Converged
                break

        final_cost = self.cost_model.estimate_cost(current)
        self.stats["cost_reduction"] = original_cost - final_cost

        return current

    def _morphism_key(self, morphism: Morphism) -> str:
        """
        Generate a hashable key for a morphism.

        Used for detecting cycles in exhaustive search.
        """
        # Simple implementation: use repr
        # In practice, would need something more robust
        return repr(morphism)

    def get_stats(self) -> dict:
        """
        Get optimization statistics.

        Returns:
            Dictionary with stats (iterations, rewrites, improvement, etc.)
        """
        return self.stats.copy()

    def explain(self, original: Morphism, optimized: Morphism) -> str:
        """
        Explain the optimization that was performed.

        Args:
            original: Original morphism
            optimized: Optimized morphism

        Returns:
            Human-readable explanation
        """
        orig_cost = self.cost_model.estimate_cost(original)
        opt_cost = self.cost_model.estimate_cost(optimized)
        improvement = orig_cost - opt_cost
        percent = (improvement / orig_cost * 100) if orig_cost > 0 else 0

        explanation = f"""
Optimization Summary:
  Strategy: {self.strategy}
  Iterations: {self.stats['iterations']}
  Rewrites applied: {self.stats['rewrites_applied']}
  Rules tried: {self.stats['rules_tried']}

  Original cost: {orig_cost:.4f}
  Optimized cost: {opt_cost:.4f}
  Improvement: {improvement:.4f} ({percent:.1f}%)

  Original: {original}
  Optimized: {optimized}
"""
        return explanation


def optimize(
    morphism: Morphism,
    strategy: str = "greedy",
    cost_model: Optional[CostModel] = None,
    max_iterations: int = 100,
) -> Morphism:
    """
    Convenience function to optimize a morphism.

    Args:
        morphism: The morphism to optimize
        strategy: Optimization strategy ("greedy", "exhaustive", "iterative")
        cost_model: Cost model (default: DefaultCostModel)
        max_iterations: Maximum iterations

    Returns:
        Optimized morphism

    Example:
        >>> from quiver.bicategorical import optimize
        >>> optimized = optimize(my_pipeline, strategy="greedy")
    """
    optimizer = Optimizer(
        strategy=strategy,
        cost_model=cost_model,
        max_iterations=max_iterations,
    )
    return optimizer.optimize(morphism)
