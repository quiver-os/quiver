"""
Bicategory operations for relations.

This module implements the core operations of bicategories of relations:
- Intersection (R ∩ S): Edges present in both relations
- Union (R ∪ S): Edges present in either relation
- Identity (id_A): Identity relation on a type
- Filter: Subidentity relations (predicates)

These operations enable powerful compositional queries with mathematical guarantees.
"""

from typing import Any, Callable, Set, Union, Optional
from quiver.experimental.relations.morphism import (
    RelationalMorphism,
    Cardinality,
    RelationType,
)

# Import Expression type for type hints
try:
    from quiver.query.expressions import Expression
except ImportError:
    Expression = None  # Graceful fallback if query module not available


class IntersectionMorphism(RelationalMorphism):
    """
    Intersection of two relations: R ∩ S.

    Returns edges that are present in BOTH relations.
    Useful for combining evidence from multiple sources with high confidence.

    Mathematical properties:
    - Commutative: R ∩ S = S ∩ R
    - Associative: (R ∩ S) ∩ T = R ∩ (S ∩ T)
    - Idempotent: R ∩ R = R

    Examples:
        >>> # High confidence protein-disease links
        >>> manual = InMemoryRelationalMorphism("manual", Protein, Disease)
        >>> computed = InMemoryRelationalMorphism("computed", Protein, Disease)
        >>>
        >>> # Only keep links found by BOTH methods
        >>> high_confidence = manual & computed
        >>>
        >>> # Use in queries
        >>> gene_to_disease = codes_for >> high_confidence
    """

    def __init__(
        self,
        left: RelationalMorphism,
        right: RelationalMorphism,
        **kwargs
    ):
        """
        Initialize intersection of two relations.

        Args:
            left: First relation
            right: Second relation (must have same domain/codomain as left)
            **kwargs: Additional parameters

        Raises:
            TypeError: If domain/codomain don't match
        """
        if left.dom != right.dom or left.cod != right.cod:
            raise TypeError(
                f"Cannot intersect relations with different types.\n"
                f"Left: {left.dom.name} → {left.cod.name}\n"
                f"Right: {right.dom.name} → {right.cod.name}"
            )

        # Intersection is at least as restrictive as either input
        result_cardinality = self._intersect_cardinalities(
            left.cardinality,
            right.cardinality
        )

        super().__init__(
            name=f"({left.name} ∩ {right.name})",
            dom=left.dom,
            cod=left.cod,
            cardinality=result_cardinality,
            relation_type=RelationType.RELATIONAL,
            cost=left.cost + right.cost,  # Need to execute both
            latency=max(left.latency, right.latency),  # Can execute in parallel
            **kwargs
        )

        self.left = left
        self.right = right

    def _validate_input(self, data: Any) -> None:
        """Override parent validation - accept any input."""
        pass

    def _intersect_cardinalities(
        self,
        card1: Cardinality,
        card2: Cardinality
    ) -> Cardinality:
        """
        Determine cardinality of intersection.

        Intersection is more restrictive, so it can reduce cardinality.
        For example, N:N ∩ 1:N could be 1:N or even 1:1.
        Conservative estimate: take the more restrictive.
        """
        # Order by restrictiveness
        order = [
            Cardinality.ONE_TO_ONE,
            Cardinality.MANY_TO_ONE,
            Cardinality.ONE_TO_MANY,
            Cardinality.MANY_TO_MANY,
        ]

        # Return more restrictive cardinality
        if order.index(card1) <= order.index(card2):
            return card1
        return card2

    def execute_impl(self, data: Any) -> Set[Any]:
        """
        Execute intersection: return results in BOTH relations.

        Args:
            data: Input value

        Returns:
            Set of values present in both relations
        """
        left_results = self.left.execute(data)
        right_results = self.right.execute(data)

        # Ensure both are sets for intersection
        if not isinstance(left_results, set):
            left_results = {left_results} if left_results is not None else set()
        if not isinstance(right_results, set):
            right_results = {right_results} if right_results is not None else set()

        # Set intersection
        result = left_results & right_results

        # Handle cardinality
        if self.cardinality == Cardinality.ONE_TO_ONE:
            return next(iter(result)) if result else None
        elif self.cardinality == Cardinality.MANY_TO_ONE:
            return next(iter(result)) if result else None
        else:
            return result


class UnionMorphism(RelationalMorphism):
    """
    Union of two relations: R ∪ S.

    Returns edges that are present in EITHER relation.
    Useful for combining evidence from multiple sources comprehensively.

    Mathematical properties:
    - Commutative: R ∪ S = S ∪ R
    - Associative: (R ∪ S) ∪ T = R ∪ (S ∪ T)
    - Idempotent: R ∪ R = R

    Examples:
        >>> # Comprehensive protein-disease links from all sources
        >>> manual = InMemoryRelationalMorphism("manual", Protein, Disease)
        >>> literature = InMemoryRelationalMorphism("literature", Protein, Disease)
        >>> ai_predicted = InMemoryRelationalMorphism("ai", Protein, Disease)
        >>>
        >>> # Combine all evidence
        >>> all_evidence = manual | literature | ai_predicted
        >>>
        >>> # Use in queries
        >>> gene_to_disease = codes_for >> all_evidence
    """

    def __init__(
        self,
        left: RelationalMorphism,
        right: RelationalMorphism,
        **kwargs
    ):
        """
        Initialize union of two relations.

        Args:
            left: First relation
            right: Second relation (must have same domain/codomain as left)
            **kwargs: Additional parameters

        Raises:
            TypeError: If domain/codomain don't match
        """
        if left.dom != right.dom or left.cod != right.cod:
            raise TypeError(
                f"Cannot union relations with different types.\n"
                f"Left: {left.dom.name} → {left.cod.name}\n"
                f"Right: {right.dom.name} → {right.cod.name}"
            )

        # Union is at least as permissive as either input
        result_cardinality = self._union_cardinalities(
            left.cardinality,
            right.cardinality
        )

        super().__init__(
            name=f"({left.name} ∪ {right.name})",
            dom=left.dom,
            cod=left.cod,
            cardinality=result_cardinality,
            relation_type=RelationType.RELATIONAL,
            cost=left.cost + right.cost,  # Need to execute both
            latency=max(left.latency, right.latency),  # Can execute in parallel
            **kwargs
        )

        self.left = left
        self.right = right

    def _validate_input(self, data: Any) -> None:
        """Override parent validation - accept any input."""
        pass

    def _union_cardinalities(
        self,
        card1: Cardinality,
        card2: Cardinality
    ) -> Cardinality:
        """
        Determine cardinality of union.

        Union is more permissive, so it can increase cardinality.
        For example, 1:1 ∪ 1:N must be at least 1:N.
        Conservative estimate: take the more permissive.
        """
        # Order by restrictiveness
        order = [
            Cardinality.ONE_TO_ONE,
            Cardinality.MANY_TO_ONE,
            Cardinality.ONE_TO_MANY,
            Cardinality.MANY_TO_MANY,
        ]

        # Return more permissive cardinality
        if order.index(card1) >= order.index(card2):
            return card1
        return card2

    def execute_impl(self, data: Any) -> Set[Any]:
        """
        Execute union: return results in EITHER relation.

        Args:
            data: Input value

        Returns:
            Set of values present in either relation
        """
        left_results = self.left.execute(data)
        right_results = self.right.execute(data)

        # Ensure both are sets for union
        if not isinstance(left_results, set):
            left_results = {left_results} if left_results is not None else set()
        if not isinstance(right_results, set):
            right_results = {right_results} if right_results is not None else set()

        # Set union
        result = left_results | right_results

        # Handle cardinality
        if self.cardinality == Cardinality.ONE_TO_ONE:
            if len(result) > 1:
                raise ValueError(f"Union cardinality violation: expected 1, got {len(result)}")
            return next(iter(result)) if result else None
        elif self.cardinality == Cardinality.MANY_TO_ONE:
            if len(result) > 1:
                raise ValueError(f"Union cardinality violation: expected ≤1, got {len(result)}")
            return next(iter(result)) if result else None
        else:
            return result


class Identity(RelationalMorphism):
    """
    Identity relation on a type: id_A.

    Maps every element to itself. The identity for composition.

    Mathematical properties:
    - Left identity: id_A >> R = R
    - Right identity: R >> id_B = R
    - Self-adjoint: id_A.dagger() = id_A
    - Idempotent: id_A >> id_A = id_A

    Examples:
        >>> # Identity on Gene type
        >>> id_gene = Identity(Gene)
        >>>
        >>> # Identity laws
        >>> assert id_gene >> codes_for == codes_for  # Left identity
        >>> assert codes_for >> id_protein == codes_for  # Right identity
        >>>
        >>> # Execute: returns input unchanged
        >>> result = id_gene.execute("BRCA1")
        >>> assert result == "BRCA1"
    """

    def __init__(self, type_obj):
        """
        Initialize identity relation on a type.

        Args:
            type_obj: The type (DataType) this identity is over
        """
        super().__init__(
            name=f"id_{type_obj.name}",
            dom=type_obj,
            cod=type_obj,
            cardinality=Cardinality.ONE_TO_ONE,
            relation_type=RelationType.FUNCTIONAL,
            cost=0.0,  # Identity has no cost
            latency=0.0,
        )

    def _validate_input(self, data: Any) -> None:
        """Override parent validation - accept any input."""
        pass

    def execute_impl(self, data: Any) -> Any:
        """
        Execute identity: return input unchanged.

        Args:
            data: Input value

        Returns:
            Same value
        """
        return data

    def reverse(self) -> "Identity":
        """Identity is self-adjoint: id⁻¹ = id."""
        return self


class Filter(RelationalMorphism):
    """
    Filter relation (subidentity / thinning).

    Mathematically: F ⊆ id_A (subset of identity)

    Filters elements based on a predicate. Only elements satisfying the
    predicate pass through. This is like a WHERE clause in SQL.

    Mathematical properties:
    - F ⊆ id (subset of identity)
    - F >> F = F (idempotent)
    - Modular law: (R >> S) ∩ F ⊆ R >> (S ∩ (R† >> F))

    Examples:
        >>> # Filter to only tumor suppressor genes
        >>> tumor_suppressors = Filter(
        ...     Gene,
        ...     predicate=lambda g: "tumor suppressor" in g["function"],
        ...     name="tumor_suppressors"
        ... )
        >>>
        >>> # Use in composition
        >>> cancer_pathway = tumor_suppressors >> codes_for >> associated_with
        >>>
        >>> # Only high-prevalence diseases
        >>> major_diseases = Filter(
        ...     Disease,
        ...     predicate=lambda d: d["prevalence"] > 100000
        ... )
        >>>
        >>> # Complex filtered query
        >>> precision_medicine = (
        ...     Filter(Gene, lambda g: g["chromosome"] == "17") >>
        ...     codes_for >>
        ...     associated_with >>
        ...     major_diseases
        ... )
    """

    def __init__(
        self,
        type_obj,
        predicate: Union[Callable[[Any], bool], "Expression"],
        name: Optional[str] = None,
        **kwargs
    ):
        """
        Initialize filter relation.

        Args:
            type_obj: The type this filter operates on
            predicate: Either a Python function or a query Expression.
                      Functions are flexible but may not compile to backends.
                      Expressions (from quiver.query) always compile to backends.
            name: Optional name for the filter (default: "filter_{type}")
            **kwargs: Additional parameters

        Examples:
            >>> from quiver.query import Q
            >>>
            >>> # Using expression (compilable to backends)
            >>> filter1 = Filter(Gene, Q.chromosome == "17")
            >>>
            >>> # Using lambda (flexible, may not compile)
            >>> filter2 = Filter(Gene, lambda g: g["chromosome"] == "17")
        """
        super().__init__(
            name=name or f"filter_{type_obj.name}",
            dom=type_obj,
            cod=type_obj,
            cardinality=Cardinality.ONE_TO_ONE,  # Filters are partial functions
            relation_type=RelationType.FUNCTIONAL,
            cost=0.1,  # Small cost for predicate evaluation
            latency=0.0,
            **kwargs
        )

        # Store predicate and determine if it's an expression
        self.predicate = predicate
        self._is_expression = Expression is not None and isinstance(predicate, Expression)

        # If it's a callable, also store it as _predicate_func for execution
        if callable(predicate):
            self._predicate_func = predicate
        elif self._is_expression:
            # For expressions, we'll need to compile or evaluate
            self._predicate_func = None
        else:
            raise TypeError(
                f"Predicate must be callable or Expression, got {type(predicate)}"
            )

    def _validate_input(self, data: Any) -> None:
        """Override parent validation - accept any input."""
        pass

    def execute_impl(self, data: Any) -> Optional[Any]:
        """
        Execute filter: return input if predicate satisfied, else None.

        Args:
            data: Input value

        Returns:
            Input if predicate(input) is True, else None
        """
        if self._predicate_func:
            # Use callable predicate
            if self._predicate_func(data):
                return data
            return None
        else:
            # Expression: We can't evaluate it directly in Python
            # This would need backend-specific evaluation
            # For now, raise an error - expressions must be compiled to backend
            raise NotImplementedError(
                "Expression-based filters cannot be executed in-memory. "
                "They must be compiled to a backend (SQL, Cypher, etc.)."
            )

    def reverse(self) -> "Filter":
        """Filter is self-adjoint: F⁻¹ = F (since F ⊆ id and id⁻¹ = id)."""
        return self

    def can_compile(self) -> bool:
        """
        Check if this filter can be compiled to backend query languages.

        Returns:
            True if predicate is an Expression, False if it's a Python function.
        """
        return self._is_expression

    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """
        Compile filter to SQL WHERE clause.

        Args:
            table_alias: Optional table alias for column references.

        Returns:
            SQL WHERE clause fragment.

        Raises:
            TypeError: If predicate is not an Expression.

        Example:
            >>> from quiver.query import Q
            >>> filter = Filter(Gene, (Q.chromosome == "17") & (Q.score > 0.9))
            >>> filter.compile_sql()
            "(chromosome = '17' AND score > 0.9)"
            >>> filter.compile_sql("g")
            "(g.chromosome = '17' AND g.score > 0.9)"
        """
        if not self._is_expression:
            raise TypeError(
                "Cannot compile non-expression filter to SQL. "
                "Use quiver.query expressions (e.g., Q.field == value) instead of lambdas."
            )
        return self.predicate.compile_sql(table_alias)

    def compile_cypher(self, var_name: str = "n") -> str:
        """
        Compile filter to Cypher WHERE clause.

        Args:
            var_name: Variable name for node/relationship reference.

        Returns:
            Cypher WHERE clause fragment.

        Raises:
            TypeError: If predicate is not an Expression.

        Example:
            >>> from quiver.query import Q
            >>> filter = Filter(Gene, Q.chromosome == "17")
            >>> filter.compile_cypher("g")
            "g.chromosome = '17'"
        """
        if not self._is_expression:
            raise TypeError(
                "Cannot compile non-expression filter to Cypher. "
                "Use quiver.query expressions (e.g., Q.field == value) instead of lambdas."
            )
        return self.predicate.compile_cypher(var_name)

    def compile_sparql(self, var_name: str = "?x") -> str:
        """
        Compile filter to SPARQL FILTER clause.

        Args:
            var_name: Variable name for SPARQL variable.

        Returns:
            SPARQL FILTER clause fragment.

        Raises:
            TypeError: If predicate is not an Expression.

        Example:
            >>> from quiver.query import Q
            >>> filter = Filter(Gene, Q.chromosome == "17")
            >>> filter.compile_sparql("?gene")
            "?gene = '17'"
        """
        if not self._is_expression:
            raise TypeError(
                "Cannot compile non-expression filter to SPARQL. "
                "Use quiver.query expressions (e.g., Q.field == value) instead of lambdas."
            )
        return self.predicate.compile_sparql(var_name)

    def __and__(self, other: "Filter") -> "Filter":
        """
        Intersection of two filters: both predicates must hold.

        Args:
            other: Another filter on the same type

        Returns:
            Filter that requires both predicates

        Example:
            >>> chr17 = Filter(Gene, lambda g: g["chromosome"] == "17")
            >>> tumor_sup = Filter(Gene, lambda g: "tumor suppressor" in g["function"])
            >>> both = chr17 & tumor_sup
        """
        if not isinstance(other, Filter):
            return super().__and__(other)

        if self.dom != other.dom:
            raise TypeError("Can only combine filters on same type")

        return Filter(
            self.dom,
            predicate=lambda x: self.predicate(x) and other.predicate(x),
            name=f"({self.name} ∧ {other.name})"
        )

    def __or__(self, other: "Filter") -> "Filter":
        """
        Union of two filters: either predicate can hold.

        Args:
            other: Another filter on the same type

        Returns:
            Filter that requires either predicate

        Example:
            >>> oncogene = Filter(Gene, lambda g: "oncogene" in g["function"])
            >>> tumor_sup = Filter(Gene, lambda g: "tumor suppressor" in g["function"])
            >>> cancer_gene = oncogene | tumor_sup
        """
        if not isinstance(other, Filter):
            return super().__or__(other)

        if self.dom != other.dom:
            raise TypeError("Can only combine filters on same type")

        return Filter(
            self.dom,
            predicate=lambda x: self.predicate(x) or other.predicate(x),
            name=f"({self.name} ∨ {other.name})"
        )
