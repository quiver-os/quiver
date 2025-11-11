"""
Relational morphisms for bicategories of relations.

Extends Quiver's Morphism class with relational semantics.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from quiver.core.morphism import Morphism
from quiver.effects import Effect


class Cardinality(Enum):
    """
    Cardinality constraints for relations.

    Specifies the multiplicity of a relational morphism:
    - ONE_TO_ONE: Each source maps to exactly one target (bijection)
    - ONE_TO_MANY: Each source maps to multiple targets
    - MANY_TO_ONE: Multiple sources map to one target
    - MANY_TO_MANY: General relation (most expressive)

    Examples:
        - Gene → Protein: ONE_TO_MANY (one gene, many isoforms)
        - Protein → Disease: MANY_TO_MANY (complex associations)
        - Patient → MedicalRecord: ONE_TO_ONE (unique mapping)
    """
    ONE_TO_ONE = "1:1"
    ONE_TO_MANY = "1:N"
    MANY_TO_ONE = "N:1"
    MANY_TO_MANY = "N:N"


class RelationType(Enum):
    """
    Type of relation in the bicategory.

    - FUNCTIONAL: A total, deterministic function (standard Morphism)
    - PARTIAL: A partial function (may not be defined for all inputs)
    - RELATIONAL: A general relation (many-to-many possible)
    - BIJECTIVE: Has an inverse (isomorphism)
    """
    FUNCTIONAL = "functional"
    PARTIAL = "partial"
    RELATIONAL = "relational"
    BIJECTIVE = "bijective"


class RelationalMorphism(Morphism):
    """
    A morphism in a bicategory of relations.

    Extends Quiver's Morphism with relational semantics:
    - Can represent many-to-many relationships
    - Has dagger operation (formal opposite/converse)
    - Participates in Frobenius structure
    - Used in relational ologs for knowledge representation

    Key differences from functional morphisms:
    1. Cardinality constraints (1:1, 1:N, N:1, N:N)
    2. Dagger operation: R† : B → A for R : A → B
    3. Can represent non-functional relations

    Mathematical properties:
    - Composition: R >> S is relational composition
    - Dagger is an involution: (R†)† = R
    - Can participate in Frobenius laws

    Examples:
        >>> # Biomedical knowledge graph
        >>> from quiver.core.types import DataType
        >>>
        >>> Gene = DataType("Gene", dict)
        >>> Protein = DataType("Protein", dict)
        >>>
        >>> codes_for = RelationalMorphism(
        ...     "codes_for",
        ...     Gene,
        ...     Protein,
        ...     cardinality=Cardinality.ONE_TO_MANY
        ... )
        >>>
        >>> # Dagger gives reverse relation
        >>> coded_by = codes_for.dagger()  # Protein → Gene
        >>>
        >>> # Compose with other relations
        >>> Disease = DataType("Disease", dict)
        >>> associated_with = RelationalMorphism(
        ...     "associated_with",
        ...     Protein,
        ...     Disease,
        ...     cardinality=Cardinality.MANY_TO_MANY
        ... )
        >>>
        >>> # Gene → Disease pathway
        >>> gene_to_disease = codes_for >> associated_with
    """

    def __init__(
        self,
        name: str,
        dom,
        cod,
        cardinality: Cardinality = Cardinality.MANY_TO_MANY,
        relation_type: RelationType = RelationType.RELATIONAL,
        cost: float | None = None,
        latency: float | None = None,
        **params: Any,
    ):
        """
        Initialize a relational morphism.

        Args:
            name: Morphism name
            dom: Domain (source type)
            cod: Codomain (target type)
            cardinality: Cardinality constraint
            relation_type: Type of relation
            cost: Resource cost (inherited from Morphism)
            latency: Expected latency in ms (inherited from Morphism)
            **params: Additional parameters
        """
        super().__init__(name, dom, cod, cost=cost, latency=latency, **params)

        self.cardinality = cardinality
        self.relation_type = relation_type

    @property
    def is_functional(self) -> bool:
        """Check if this relation is actually a function."""
        return self.relation_type == RelationType.FUNCTIONAL

    def reverse(self) -> RelationalMorphism:
        """
        Return the reverse (converse) of this relation.

        For a relation R : A → B, the reverse is R⁻¹ : B → A.
        This reverses the direction of the relation.

        Mathematical properties:
        - R.reverse().reverse() == R (involution)
        - (R >> S).reverse() == S.reverse() >> R.reverse() (contravariant)
        - For functional morphisms, reverse may represent mathematical inverse

        Returns:
            RelationalMorphism with reversed domain/codomain

        Examples:
            >>> # treats: Drug → Disease
            >>> treats = RelationalMorphism("treats", Drug, Disease)
            >>>
            >>> # treated_by: Disease → Drug (the reverse relation)
            >>> treated_by = treats.reverse()
            >>>
            >>> # Or using ~ operator:
            >>> treated_by = ~treats
            >>>
            >>> assert treated_by.dom == Disease
            >>> assert treated_by.cod == Drug
            >>>
            >>> # Involution property
            >>> assert treats.reverse().reverse().dom == treats.dom
        """
        return RelationalMorphism(
            name=f"{self.name}⁻¹",
            dom=self.cod,  # Swap domain and codomain
            cod=self.dom,
            cardinality=self._reverse_cardinality(),
            relation_type=self.relation_type,
            cost=self.cost,
            latency=self.latency,
            **self.params
        )

    def dagger(self) -> RelationalMorphism:
        """
        Alias for reverse() - for mathematical precision.

        This method exists for compatibility with category theory literature,
        where the dagger (†) or converse (°) notation is standard.

        For most users, prefer .reverse() or the ~ operator.

        Returns:
            Same as .reverse()

        Examples:
            >>> # These are all equivalent:
            >>> r1 = treats.reverse()  # Recommended
            >>> r2 = ~treats           # Concise
            >>> r3 = treats.dagger()   # Mathematical
        """
        return self.reverse()

    def __invert__(self) -> RelationalMorphism:
        """
        Support ~ operator for reverse.

        This provides a concise syntax for reversing relations,
        especially useful in complex compositions.

        Returns:
            Same as .reverse()

        Examples:
            >>> # Concise composition with reverses
            >>> query = codes_for >> associated_with >> ~treats
            >>> # Equivalent to:
            >>> query = codes_for >> associated_with >> treats.reverse()
            >>>
            >>> # Multiple reverses
            >>> query = ~codes_for >> ~participates_in
        """
        return self.reverse()

    def _reverse_cardinality(self) -> Cardinality:
        """
        Reverse the cardinality for the dagger operation.

        - 1:1 → 1:1 (bijection reverses to bijection)
        - 1:N → N:1 (one-to-many reverses to many-to-one)
        - N:1 → 1:N (many-to-one reverses to one-to-many)
        - N:N → N:N (many-to-many is symmetric)
        """
        mapping = {
            Cardinality.ONE_TO_ONE: Cardinality.ONE_TO_ONE,
            Cardinality.ONE_TO_MANY: Cardinality.MANY_TO_ONE,
            Cardinality.MANY_TO_ONE: Cardinality.ONE_TO_MANY,
            Cardinality.MANY_TO_MANY: Cardinality.MANY_TO_MANY,
        }
        return mapping[self.cardinality]

    def __and__(self, other):
        """
        Intersection of two relations: R ∩ S.

        Returns a relation containing only edges present in BOTH relations.

        Args:
            other: Another relational morphism with same domain/codomain

        Returns:
            IntersectionMorphism representing R ∩ S

        Examples:
            >>> # High confidence = intersection of two sources
            >>> manual = RelationalMorphism("manual", Protein, Disease)
            >>> computed = RelationalMorphism("computed", Protein, Disease)
            >>> high_confidence = manual & computed
        """
        from quiver.experimental.relations.operations import IntersectionMorphism
        return IntersectionMorphism(self, other)

    def __or__(self, other):
        """
        Union of two relations: R ∪ S.

        Returns a relation containing edges present in EITHER relation.

        Args:
            other: Another relational morphism with same domain/codomain

        Returns:
            UnionMorphism representing R ∪ S

        Examples:
            >>> # Comprehensive = union of all sources
            >>> manual = RelationalMorphism("manual", Protein, Disease)
            >>> literature = RelationalMorphism("literature", Protein, Disease)
            >>> ai = RelationalMorphism("ai", Protein, Disease)
            >>> all_evidence = manual | literature | ai
        """
        from quiver.experimental.relations.operations import UnionMorphism
        return UnionMorphism(self, other)

    def __rshift__(self, other):
        """
        Compose relational morphisms sequentially.

        Overrides parent to ensure composition returns RelationalMorphism
        with proper cardinality tracking.

        Args:
            other: Morphism to compose with

        Returns:
            Composed RelationalMorphism

        Examples:
            >>> gene_to_disease = codes_for >> associated_with
            >>> assert isinstance(gene_to_disease, RelationalMorphism)
            >>> assert gene_to_disease.cardinality == Cardinality.MANY_TO_MANY
        """
        # Let parent handle type checking
        result = super().__rshift__(other)

        # If composing with another RelationalMorphism, return RelationalMorphism
        if isinstance(other, RelationalMorphism):
            # Determine resulting cardinality
            result_cardinality = self._compose_cardinalities(
                self.cardinality,
                other.cardinality
            )

            # Determine if result is functional
            result_is_functional = self.is_functional and other.is_functional
            result_type = (
                RelationType.FUNCTIONAL if result_is_functional
                else RelationType.RELATIONAL
            )

            # Create new RelationalMorphism for the composition
            return RelationalMorphism(
                name=f"{self.name} >> {other.name}",
                dom=self.dom,
                cod=other.cod,
                cardinality=result_cardinality,
                relation_type=result_type,
                cost=self.cost + other.cost,
                latency=self.latency + other.latency,
            )

        # Otherwise return the parent result (Diagram)
        return result

    def _compose_cardinalities(
        self,
        card1: Cardinality,
        card2: Cardinality
    ) -> Cardinality:
        """
        Determine cardinality of composed relations.

        Composition rules:
        - 1:1 >> 1:1 = 1:1 (bijection composed with bijection)
        - 1:1 >> 1:N = 1:N
        - 1:N >> N:1 = 1:1 (potentially!)
        - Otherwise: generally many-to-many

        This is a simplification - full analysis would track more precisely.
        """
        # Both one-to-one → one-to-one
        if card1 == Cardinality.ONE_TO_ONE and card2 == Cardinality.ONE_TO_ONE:
            return Cardinality.ONE_TO_ONE

        # 1:N >> N:1 could be 1:1, but conservatively say N:N
        # (would need range analysis to know)
        if card1 == Cardinality.ONE_TO_MANY and card2 == Cardinality.MANY_TO_ONE:
            return Cardinality.MANY_TO_MANY

        # 1:1 >> anything maintains the "anything"
        if card1 == Cardinality.ONE_TO_ONE:
            return card2

        # anything >> 1:1 maintains the "anything"
        if card2 == Cardinality.ONE_TO_ONE:
            return card1

        # 1:N >> 1:N = 1:N
        if card1 == Cardinality.ONE_TO_MANY and card2 == Cardinality.ONE_TO_MANY:
            return Cardinality.ONE_TO_MANY

        # N:1 >> N:1 = N:1
        if card1 == Cardinality.MANY_TO_ONE and card2 == Cardinality.MANY_TO_ONE:
            return Cardinality.MANY_TO_ONE

        # Default: many-to-many
        return Cardinality.MANY_TO_MANY

    def execute_impl(self, data):
        """
        Execute the relational morphism.

        By default, relational morphisms don't have concrete implementations.
        Subclasses should override this method to provide actual execution logic.

        For knowledge graphs, this might query a graph database.
        For data transformations, this might apply a mapping.

        Args:
            data: Input data matching domain type

        Returns:
            Output data (may be a set/list for many-to-many relations)

        Raises:
            NotImplementedError: If no implementation provided
        """
        raise NotImplementedError(
            f"RelationalMorphism '{self.name}' has no execution implementation. "
            f"This is a structural relation - either provide execute_impl() "
            f"or use this for composition and optimization only."
        )

    def __repr__(self) -> str:
        """String representation showing relational nature."""
        card_symbol = {
            Cardinality.ONE_TO_ONE: "⟷",
            Cardinality.ONE_TO_MANY: "→*",
            Cardinality.MANY_TO_ONE: "*→",
            Cardinality.MANY_TO_MANY: "↔",
        }.get(self.cardinality, "→")

        pure_indicator = "⚡" if self.effects == Effect.PURE else "💫"

        return f"{pure_indicator} {self.name}: {self.dom} {card_symbol} {self.cod}"
