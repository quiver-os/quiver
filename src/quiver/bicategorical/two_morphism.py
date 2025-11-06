"""
2-Morphisms: Transformations between morphisms.

In a bicategory, a 2-morphism α: f ⇒ g is a transformation from
morphism f to morphism g (where both have the same domain and codomain).

2-morphisms represent rewrites or optimizations that preserve semantics.
"""

from typing import Any, Optional
from quiver.core.morphism import Morphism


class TwoMorphism:
    """
    A 2-morphism α: f ⇒ g representing a transformation between morphisms.

    In bicategorical terms, if f, g : A → B are 1-morphisms, then
    α: f ⇒ g is a 2-morphism witnessing that f can be rewritten to g.

    2-morphisms can be:
    - Semantic equivalences: f and g produce the same results
    - Optimizations: g is more efficient than f
    - Approximations: g approximates f within some tolerance

    Attributes:
        source: The source 1-morphism f
        target: The target 1-morphism g
        name: Descriptive name for this rewrite
        preserve_semantics: Whether g is semantically equivalent to f
        improvement: Optional metric of how much better g is (e.g., cost reduction)

    Example:
        >>> # Two morphisms that do the same thing
        >>> f = filter1 >> filter2  # Two consecutive filters
        >>> g = combined_filter     # Single fused filter
        >>> # Create 2-morphism witnessing the equivalence
        >>> alpha = TwoMorphism(f, g, "filter_fusion", preserve_semantics=True)
    """

    def __init__(
        self,
        source: Morphism,
        target: Morphism,
        name: str,
        preserve_semantics: bool = True,
        improvement: Optional[float] = None,
        metadata: Optional[dict] = None,
    ):
        """
        Create a 2-morphism.

        Args:
            source: The source 1-morphism f
            target: The target 1-morphism g
            name: Descriptive name for this rewrite
            preserve_semantics: Whether g is semantically equivalent to f
            improvement: Optional metric (e.g., cost reduction, speedup factor)
            metadata: Additional information about the rewrite

        Raises:
            ValueError: If source and target don't have matching domain/codomain
        """
        # Verify that f and g have the same type signature
        if source.dom != target.dom:
            raise ValueError(
                f"2-morphism source/target must have same domain. "
                f"Got {source.dom} vs {target.dom}"
            )

        if source.cod != target.cod:
            raise ValueError(
                f"2-morphism source/target must have same codomain. "
                f"Got {source.cod} vs {target.cod}"
            )

        self.source = source
        self.target = target
        self.name = name
        self.preserve_semantics = preserve_semantics
        self.improvement = improvement
        self.metadata = metadata or {}

    def apply(self) -> Morphism:
        """
        Apply the 2-morphism, returning the target morphism.

        Returns:
            The rewritten target morphism
        """
        return self.target

    def inverse(self) -> "TwoMorphism":
        """
        Create the inverse 2-morphism (if it exists).

        Only valid for semantic equivalences.

        Returns:
            2-morphism from target back to source

        Raises:
            ValueError: If this is not a semantic equivalence
        """
        if not self.preserve_semantics:
            raise ValueError(
                f"Cannot invert non-semantic-preserving 2-morphism {self.name}"
            )

        # Invert the improvement metric
        inv_improvement = None
        if self.improvement is not None:
            inv_improvement = -self.improvement

        return TwoMorphism(
            source=self.target,
            target=self.source,
            name=f"inv({self.name})",
            preserve_semantics=True,
            improvement=inv_improvement,
            metadata=self.metadata,
        )

    def compose_vertical(self, other: "TwoMorphism") -> "TwoMorphism":
        """
        Vertical composition: compose 2-morphisms in sequence.

        Given α: f ⇒ g and β: g ⇒ h, produces β • α: f ⇒ h.

        This is composition in the 2-category direction.

        Args:
            other: 2-morphism β: g ⇒ h

        Returns:
            Composed 2-morphism β • α: f ⇒ h

        Raises:
            ValueError: If target of self doesn't match source of other
        """
        if self.target != other.source:
            raise ValueError(
                f"Cannot compose 2-morphisms: target {self.target} "
                f"doesn't match source {other.source}"
            )

        # Compose improvements (additive)
        composed_improvement = None
        if self.improvement is not None and other.improvement is not None:
            composed_improvement = self.improvement + other.improvement
        elif self.improvement is not None:
            composed_improvement = self.improvement
        elif other.improvement is not None:
            composed_improvement = other.improvement

        return TwoMorphism(
            source=self.source,
            target=other.target,
            name=f"{other.name} • {self.name}",
            preserve_semantics=self.preserve_semantics and other.preserve_semantics,
            improvement=composed_improvement,
            metadata={**self.metadata, **other.metadata},
        )

    def __repr__(self) -> str:
        """String representation."""
        semantic = "≡" if self.preserve_semantics else "≈"
        improvement_str = ""
        if self.improvement is not None:
            improvement_str = f" (Δ={self.improvement:+.2f})"
        return f"{self.name}: {self.source} {semantic}⇒ {self.target}{improvement_str}"


def identity_2(morphism: Morphism) -> TwoMorphism:
    """
    Create the identity 2-morphism for a given morphism.

    The identity 2-morphism id_f: f ⇒ f witnesses that f rewrites to itself.

    Args:
        morphism: The morphism f

    Returns:
        Identity 2-morphism id_f: f ⇒ f

    Example:
        >>> f = some_morphism
        >>> id_f = identity_2(f)
        >>> assert id_f.source == f
        >>> assert id_f.target == f
    """
    return TwoMorphism(
        source=morphism,
        target=morphism,
        name=f"id_{morphism.name}",
        preserve_semantics=True,
        improvement=0.0,
    )
