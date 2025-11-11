"""
In-memory backend for relational morphisms.

Stores relations as Python data structures and executes queries in memory.
Perfect for:
- Testing and development
- Small datasets
- Prototyping queries before connecting to real backends
"""

from typing import Dict, Set, Any, Optional, List, Union
from collections import defaultdict

from quiver.experimental.relations.morphism import (
    RelationalMorphism,
    Cardinality,
    RelationType,
)


class InMemoryRelationalMorphism(RelationalMorphism):
    """
    Relational morphism backed by in-memory data structures.

    Stores relations as a dictionary mapping source IDs to sets of target IDs.
    Supports all cardinalities (1:1, 1:N, N:1, N:N).

    Examples:
        >>> # One-to-many: Gene → Proteins
        >>> codes_for = InMemoryRelationalMorphism(
        ...     "codes_for",
        ...     Gene,
        ...     Protein,
        ...     relation_data={
        ...         "BRCA1": {"BRCA1_protein_v1", "BRCA1_protein_v2"},
        ...         "TP53": {"P53_protein"},
        ...     },
        ...     cardinality=Cardinality.ONE_TO_MANY
        ... )
        >>>
        >>> # Execute query
        >>> proteins = codes_for.execute("BRCA1")
        >>> # Returns: {"BRCA1_protein_v1", "BRCA1_protein_v2"}
        >>>
        >>> # Compose relations
        >>> associated_with = InMemoryRelationalMorphism(
        ...     "associated_with",
        ...     Protein,
        ...     Disease,
        ...     relation_data={
        ...         "BRCA1_protein_v1": {"breast_cancer", "ovarian_cancer"},
        ...         "P53_protein": {"lung_cancer", "breast_cancer"},
        ...     }
        ... )
        >>>
        >>> # Multi-hop query
        >>> gene_to_disease = codes_for >> associated_with
        >>> diseases = gene_to_disease.execute("BRCA1")
        >>> # Returns: {"breast_cancer", "ovarian_cancer"}
    """

    def __init__(
        self,
        name: str,
        dom,
        cod,
        relation_data: Optional[Dict[Any, Set[Any]]] = None,
        cardinality: Cardinality = Cardinality.MANY_TO_MANY,
        relation_type: RelationType = RelationType.RELATIONAL,
        **kwargs
    ):
        """
        Initialize in-memory relational morphism.

        Args:
            name: Relation name (e.g., "codes_for", "associated_with")
            dom: Domain type
            cod: Codomain type
            relation_data: Dictionary mapping sources to sets of targets
                          {source_id: {target_id1, target_id2, ...}}
            cardinality: Cardinality constraint
            relation_type: FUNCTIONAL or RELATIONAL
            **kwargs: Additional parameters for RelationalMorphism
        """
        super().__init__(
            name=name,
            dom=dom,
            cod=cod,
            cardinality=cardinality,
            relation_type=relation_type,
            **kwargs
        )

        # Store relation data
        # Use defaultdict to handle missing keys gracefully
        self.relation_data: Dict[Any, Set[Any]] = defaultdict(set)
        if relation_data:
            for source, targets in relation_data.items():
                # Ensure targets is a set
                if isinstance(targets, set):
                    self.relation_data[source] = targets
                elif isinstance(targets, (list, tuple)):
                    self.relation_data[source] = set(targets)
                else:
                    # Single target
                    self.relation_data[source] = {targets}

        # For composed morphisms, we'll need to track the composition chain
        self._is_composition = False
        self._left_morphism: Optional[RelationalMorphism] = None
        self._right_morphism: Optional[RelationalMorphism] = None

    def _validate_input(self, data: Any) -> None:
        """
        Override parent validation for in-memory relations.

        In-memory relations work with simple IDs (strings, ints, etc.),
        not complex type objects. So we skip the parent's type checking.
        """
        # No validation needed - accept any input
        pass

    def execute_impl(self, data: Any) -> Union[Any, Set[Any], List[Any]]:
        """
        Execute the relation on input data.

        Args:
            data: Input value (source ID)

        Returns:
            - For ONE_TO_ONE: Single target value or None
            - For ONE_TO_MANY: Set of target values (possibly empty)
            - For MANY_TO_ONE: Single target value or None
            - For MANY_TO_MANY: Set of target values (possibly empty)

        Raises:
            ValueError: If cardinality constraints are violated
        """
        # Handle composed morphisms
        if self._is_composition:
            return self._execute_composition(data)

        # Look up targets for this source
        targets = self.relation_data.get(data, set())

        # Return based on cardinality
        if self.cardinality == Cardinality.ONE_TO_ONE:
            if len(targets) > 1:
                raise ValueError(
                    f"Cardinality violation: ONE_TO_ONE relation '{self.name}' "
                    f"has {len(targets)} targets for source {data}"
                )
            return next(iter(targets)) if targets else None

        elif self.cardinality == Cardinality.ONE_TO_MANY:
            # Return set of targets (can be empty or have multiple)
            return targets

        elif self.cardinality == Cardinality.MANY_TO_ONE:
            if len(targets) > 1:
                raise ValueError(
                    f"Cardinality violation: MANY_TO_ONE relation '{self.name}' "
                    f"has {len(targets)} targets for source {data}"
                )
            return next(iter(targets)) if targets else None

        elif self.cardinality == Cardinality.MANY_TO_MANY:
            # Return set of targets
            return targets

        else:
            raise ValueError(f"Unknown cardinality: {self.cardinality}")

    def _execute_composition(self, data: Any) -> Union[Any, Set[Any]]:
        """
        Execute a composed morphism: (left >> right)(data).

        This implements relational composition:
        (R ; S)(x) = {z | ∃y. (x,y) ∈ R ∧ (y,z) ∈ S}

        Args:
            data: Input value

        Returns:
            Result of composition
        """
        if not self._is_composition:
            raise ValueError("Not a composition")

        # Execute left morphism to get intermediate results
        intermediate = self._left_morphism.execute(data)

        # Handle different cardinalities of left morphism
        if isinstance(intermediate, set):
            # Left morphism returned multiple values
            # Apply right morphism to each and collect results
            all_results = set()
            for value in intermediate:
                result = self._right_morphism.execute(value)
                if isinstance(result, set):
                    all_results.update(result)
                elif result is not None:
                    all_results.add(result)

            # Return based on final cardinality
            if self.cardinality == Cardinality.ONE_TO_ONE:
                if len(all_results) > 1:
                    raise ValueError(
                        f"Composition cardinality violation: expected 1, got {len(all_results)}"
                    )
                return next(iter(all_results)) if all_results else None
            elif self.cardinality in (Cardinality.MANY_TO_ONE, Cardinality.ONE_TO_MANY, Cardinality.MANY_TO_MANY):
                return all_results
        else:
            # Left morphism returned single value
            if intermediate is None:
                return None if self.cardinality in (Cardinality.ONE_TO_ONE, Cardinality.MANY_TO_ONE) else set()

            return self._right_morphism.execute(intermediate)

    def __rshift__(self, other):
        """
        Override composition to track composition chain for execution.

        This allows us to execute composed morphisms correctly.
        """
        # Call parent to get the composed RelationalMorphism
        composed = super().__rshift__(other)

        # If both are in-memory morphisms, create an in-memory composition
        if isinstance(other, InMemoryRelationalMorphism) and isinstance(composed, RelationalMorphism):
            # Create new in-memory morphism that represents the composition
            result = InMemoryRelationalMorphism(
                name=composed.name,
                dom=composed.dom,
                cod=composed.cod,
                cardinality=composed.cardinality,
                relation_type=composed.relation_type,
                cost=composed.cost,
                latency=composed.latency,
            )

            # Mark as composition and store components
            result._is_composition = True
            result._left_morphism = self
            result._right_morphism = other

            return result

        return composed

    def add_edge(self, source: Any, target: Any) -> None:
        """
        Add a single edge to the relation.

        Args:
            source: Source ID
            target: Target ID

        Example:
            >>> relation.add_edge("BRCA1", "breast_cancer")
        """
        self.relation_data[source].add(target)

    def add_edges(self, edges: List[tuple]) -> None:
        """
        Add multiple edges to the relation.

        Args:
            edges: List of (source, target) tuples

        Example:
            >>> relation.add_edges([
            ...     ("BRCA1", "breast_cancer"),
            ...     ("BRCA1", "ovarian_cancer"),
            ...     ("TP53", "lung_cancer"),
            ... ])
        """
        for source, target in edges:
            self.add_edge(source, target)

    def get_all_sources(self) -> Set[Any]:
        """Get all source IDs in this relation."""
        return set(self.relation_data.keys())

    def get_all_targets(self) -> Set[Any]:
        """Get all target IDs in this relation."""
        all_targets = set()
        for targets in self.relation_data.values():
            all_targets.update(targets)
        return all_targets

    def size(self) -> int:
        """Return total number of edges in this relation."""
        return sum(len(targets) for targets in self.relation_data.values())

    def reverse(self) -> "InMemoryRelationalMorphism":
        """
        Return the reverse (converse) relation.

        Overrides parent to return an in-memory morphism with inverted data.

        Returns:
            InMemoryRelationalMorphism with source↔target swapped

        Examples:
            >>> # codes_for: Gene → Protein
            >>> codes_for = InMemoryRelationalMorphism(...)
            >>>
            >>> # coded_by: Protein → Gene (reverse)
            >>> coded_by = codes_for.reverse()
            >>> # Or: coded_by = ~codes_for
        """
        # Invert the relation data
        inverted_data = defaultdict(set)
        for source, targets in self.relation_data.items():
            for target in targets:
                inverted_data[target].add(source)

        # Create new morphism with inverted data
        return InMemoryRelationalMorphism(
            name=f"{self.name}⁻¹",
            dom=self.cod,  # Swap
            cod=self.dom,
            relation_data=dict(inverted_data),
            cardinality=self._reverse_cardinality(),
            relation_type=self.relation_type,
            cost=self.cost,
            latency=self.latency,
        )

    def to_dict(self) -> Dict[Any, Set[Any]]:
        """Export relation data as dictionary."""
        return dict(self.relation_data)

    def __repr__(self) -> str:
        """String representation with edge count."""
        edge_count = self.size()
        return (
            f"InMemoryRelationalMorphism('{self.name}', "
            f"{self.dom.name} {self.cardinality.value} {self.cod.name}, "
            f"{edge_count} edges)"
        )
