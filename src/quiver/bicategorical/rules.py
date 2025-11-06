"""
Concrete rewrite rules for common optimization patterns.

Implements standard optimizations:
- Filter fusion: f1 >> f2 => combined_filter
- Transform fusion: t1 >> t2 => combined_transform
- Identity elimination: f >> id => f
- Constant folding: Evaluate constant expressions
"""

from typing import Any
from discopy import monoidal
from quiver.core.morphism import Morphism, IdentityMorphism
from quiver.morphisms import Transform, Filter
from quiver.bicategorical.rewrite import RewriteRule


class FilterFusion(RewriteRule):
    """
    Fuse two consecutive filters into a single filter.

    Pattern: filter(p1) >> filter(p2)
    Rewrite: filter(lambda x: p1(x) and p2(x))

    Benefits:
    - Single pass over data instead of two
    - Reduced function call overhead
    - Better CPU cache locality

    Example:
        >>> # Before: Two separate filters
        >>> evens = Filter(Int, Int, "evens", predicate=lambda x: x % 2 == 0)
        >>> positives = Filter(Int, Int, "positives", predicate=lambda x: x > 0)
        >>> pipeline = evens >> positives
        >>>
        >>> # After fusion:
        >>> fused = Filter(Int, Int, "fused",
        ...     predicate=lambda x: x % 2 == 0 and x > 0)
    """

    def __init__(self):
        super().__init__(
            name="filter_fusion",
            description="Fuse consecutive filters into single filter",
            preserve_semantics=True,
            priority=10,  # High priority optimization
        )

    def matches(self, morphism: Morphism) -> bool:
        """Check if morphism is a composition of two filters."""
        # Check if it's a composition (Diagram with boxes)
        if not isinstance(morphism, monoidal.Diagram):
            return False

        # Need at least 2 boxes
        if len(morphism.boxes) < 2:
            return False

        # Check if last two boxes are both Filters
        # Note: In DisCoPy, boxes are stored in order
        boxes = morphism.boxes
        if len(boxes) >= 2:
            last_two = boxes[-2:]
            return all(isinstance(box, Filter) for box in last_two)

        return False

    def apply(self, morphism: Morphism) -> Morphism:
        """Fuse the two filters."""
        if not self.matches(morphism):
            raise ValueError("FilterFusion rule doesn't match this morphism")

        boxes = list(morphism.boxes)
        filter1, filter2 = boxes[-2], boxes[-1]

        # Create fused filter
        # Combine predicates with AND
        pred1 = filter1.params.get("predicate", lambda _: True)
        pred2 = filter2.params.get("predicate", lambda _: True)

        def fused_predicate(x):
            return pred1(x) and pred2(x)

        # Create a concrete fused filter class
        # Fusion reduces overhead - subtract a small amount per morphism eliminated
        FUSION_OVERHEAD_REDUCTION = 0.001  # Small reduction per fused morphism

        class FusedFilter(Filter):
            def __init__(self):
                super().__init__(
                    name=f"fused_{filter1.name}_{filter2.name}",
                    dom=filter1.dom,
                    cod=filter2.cod,
                    cost=filter1.cost + filter2.cost - FUSION_OVERHEAD_REDUCTION,
                    latency=filter1.latency + filter2.latency,
                    predicate=fused_predicate,
                )

            def execute_impl(self, data):
                # Short-circuit if previous filter rejected the input
                if data is None:
                    return None
                pred = self.params.get("predicate", lambda x: True)
                return data if pred(data) else None

        fused = FusedFilter()

        # If there are other boxes before these two, compose them
        if len(boxes) > 2:
            # Rebuild composition with fused filter
            result = boxes[0]
            for box in boxes[1:-2]:
                result = result >> box
            result = result >> fused
            return result
        else:
            return fused


class TransformFusion(RewriteRule):
    """
    Fuse two consecutive transforms into a single transform.

    Pattern: transform(f) >> transform(g)
    Rewrite: transform(g ∘ f)

    Benefits:
    - Single pass over data
    - Reduced function call overhead
    - Potential for additional algebraic optimizations

    Example:
        >>> # Before: Two separate transforms
        >>> double = Transform(Int, Int, "double", fn=lambda x: x * 2)
        >>> add_one = Transform(Int, Int, "add_one", fn=lambda x: x + 1)
        >>> pipeline = double >> add_one
        >>>
        >>> # After fusion:
        >>> fused = Transform(Int, Int, "fused", fn=lambda x: (x * 2) + 1)
    """

    def __init__(self):
        super().__init__(
            name="transform_fusion",
            description="Fuse consecutive transforms into single transform",
            preserve_semantics=True,
            priority=10,
        )

    def matches(self, morphism: Morphism) -> bool:
        """Check if morphism is a composition of two transforms."""
        if not isinstance(morphism, monoidal.Diagram):
            return False

        if len(morphism.boxes) < 2:
            return False

        boxes = morphism.boxes
        if len(boxes) >= 2:
            last_two = boxes[-2:]
            return all(isinstance(box, Transform) for box in last_two)

        return False

    def apply(self, morphism: Morphism) -> Morphism:
        """Fuse the two transforms."""
        if not self.matches(morphism):
            raise ValueError("TransformFusion rule doesn't match this morphism")

        boxes = list(morphism.boxes)
        transform1, transform2 = boxes[-2], boxes[-1]

        # Get the transformation functions
        # Handle both fn-based transforms and execute_impl-based transforms
        if "fn" in transform1.params:
            fn1 = transform1.params["fn"]
        else:
            fn1 = transform1.execute_impl

        if "fn" in transform2.params:
            fn2 = transform2.params["fn"]
        else:
            fn2 = transform2.execute_impl

        # Create fused transform (compose functions)
        def fused_fn(x):
            return fn2(fn1(x))

        # Create a concrete fused transform class
        # Fusion reduces overhead - subtract a small amount per morphism eliminated
        FUSION_OVERHEAD_REDUCTION = 0.001  # Small reduction per fused morphism

        class FusedTransform(Transform):
            def __init__(self):
                super().__init__(
                    name=f"fused_{transform1.name}_{transform2.name}",
                    dom=transform1.dom,
                    cod=transform2.cod,
                    cost=transform1.cost + transform2.cost - FUSION_OVERHEAD_REDUCTION,
                    latency=transform1.latency + transform2.latency,
                )

            def execute_impl(self, data):
                return fused_fn(data)

        fused = FusedTransform()

        # Rebuild composition if there are other boxes
        if len(boxes) > 2:
            result = boxes[0]
            for box in boxes[1:-2]:
                result = result >> box
            result = result >> fused
            return result
        else:
            return fused


class IdentityElimination(RewriteRule):
    """
    Eliminate identity morphisms from compositions.

    Pattern: f >> id  or  id >> f
    Rewrite: f

    Benefits:
    - Removes no-op operations
    - Simplifies execution graph
    - Reduces overhead

    Example:
        >>> # Before: Unnecessary identity
        >>> pipeline = transform >> identity(Result)
        >>>
        >>> # After elimination:
        >>> pipeline = transform
    """

    def __init__(self):
        super().__init__(
            name="identity_elimination",
            description="Remove identity morphisms from compositions",
            preserve_semantics=True,
            priority=5,  # Medium priority
        )

    def matches(self, morphism: Morphism) -> bool:
        """Check if morphism contains an identity."""
        if isinstance(morphism, IdentityMorphism):
            # Single identity - can be eliminated if part of larger context
            return False

        if not isinstance(morphism, monoidal.Diagram):
            return False

        # Check if any box is an identity
        return any(isinstance(box, IdentityMorphism) for box in morphism.boxes)

    def apply(self, morphism: Morphism) -> Morphism:
        """Remove identity morphisms."""
        if not self.matches(morphism):
            raise ValueError("IdentityElimination rule doesn't match this morphism")

        boxes = [box for box in morphism.boxes if not isinstance(box, IdentityMorphism)]

        if len(boxes) == 0:
            # Everything was identities - return a single identity
            return IdentityMorphism(morphism.dom)

        if len(boxes) == 1:
            return boxes[0]

        # Rebuild composition
        result = boxes[0]
        for box in boxes[1:]:
            result = result >> box
        return result


class ConstantFolding(RewriteRule):
    """
    Fold constant expressions at optimization time.

    Pattern: transform(constant_fn)
    Rewrite: Evaluate and cache the constant result

    Benefits:
    - Eliminates runtime computation
    - Reduces latency
    - Can enable further optimizations

    Note: This is a simplified version. A full implementation would
    need to track data flow to identify true constants.

    Example:
        >>> # Before: Runtime computation
        >>> compute_pi = Transform(Unit, Float, "pi", fn=lambda _: 3.14159)
        >>>
        >>> # After folding:
        >>> # (In practice, would cache the result)
    """

    def __init__(self):
        super().__init__(
            name="constant_folding",
            description="Evaluate constant expressions at optimization time",
            preserve_semantics=True,
            priority=1,  # Low priority (run after other opts)
        )

    def matches(self, morphism: Morphism) -> bool:
        """
        Check if morphism is a constant expression.

        For now, we don't implement this fully - would need data flow analysis.
        """
        # Simplified: only match if explicitly marked as constant
        return hasattr(morphism, "params") and morphism.params.get("is_constant", False)

    def apply(self, morphism: Morphism) -> Morphism:
        """Evaluate the constant expression."""
        # In a full implementation, would evaluate and cache
        # For now, just return as-is
        return morphism


class DeadCodeElimination(RewriteRule):
    """
    Eliminate computations whose results are never used.

    Pattern: ... >> unused >> ...
    Rewrite: ... >> ...

    Benefits:
    - Reduces wasted computation
    - Lower latency
    - Lower cost

    Note: Requires data flow analysis to determine what's actually used.
    """

    def __init__(self):
        super().__init__(
            name="dead_code_elimination",
            description="Remove unused computations",
            preserve_semantics=True,
            priority=2,
        )

    def matches(self, morphism: Morphism) -> bool:
        """Check if morphism contains dead code."""
        # Would need data flow analysis - not implemented yet
        return False

    def apply(self, morphism: Morphism) -> Morphism:
        """Remove dead code."""
        return morphism


class FilterPushdown(RewriteRule):
    """
    Push filters closer to data sources.

    Pattern: source >> transform >> filter
    Rewrite: source >> filter >> transform (if commutes)

    Benefits:
    - Process less data
    - Reduce memory usage
    - Lower latency

    Note: Only valid if transform and filter commute.
    """

    def __init__(self):
        super().__init__(
            name="filter_pushdown",
            description="Move filters closer to data sources",
            preserve_semantics=True,
            priority=8,
        )

    def matches(self, morphism: Morphism) -> bool:
        """Check if filter can be pushed down."""
        # Would need to check commutativity - not implemented yet
        return False

    def apply(self, morphism: Morphism) -> Morphism:
        """Push the filter down."""
        return morphism
