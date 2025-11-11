"""
Relational ologs for knowledge representation.

Based on Evan Patterson's "Knowledge Representation in Bicategories of Relations".
Relational ologs extend traditional ologs to support many-to-many relationships
and complex ontological structures.
"""

from typing import Dict, List

from quiver.core.types import DataType
from quiver.experimental.relations.morphism import (
    RelationalMorphism,
    Cardinality,
    RelationType,
)


class RelationalOlog:
    """
    Ontology log with relational structure.

    A relational olog is a knowledge representation framework that combines:
    - Ontological types (from domain vocabularies)
    - Relations between types (not just functions!)
    - Compositional semantics (relations compose via >>)

    Unlike functional ologs (which use only functions), relational ologs
    can represent:
    - Many-to-many relationships (e.g., Protein ↔ Disease)
    - Non-functional associations (e.g., similarity, co-occurrence)
    - Bidirectional transformations (via dagger operation)

    Use cases:
    - Biomedical knowledge graphs (genes, proteins, diseases, drugs)
    - Legislative networks (organizations, legislators, bills)
    - Data harmonization (FHIR ↔ OMOP, different ontologies)
    - Scientific literature analysis (papers, authors, concepts)

    Examples:
        >>> # Create a biomedical knowledge graph
        >>> bio_kg = RelationalOlog("BiomedicalKG")
        >>>
        >>> # Add types from ontologies
        >>> bio_kg.add_type("Gene", dict, uri="http://purl.obolibrary.org/obo/SO_0000704")
        >>> bio_kg.add_type("Disease", dict, uri="http://purl.obolibrary.org/obo/DOID_4")
        >>>
        >>> # Add relations (many-to-many!)
        >>> bio_kg.add_relation(
        ...     "associated_with",
        ...     "Gene",
        ...     "Disease",
        ...     cardinality=Cardinality.MANY_TO_MANY
        ... )
        >>>
        >>> # Compose relations
        >>> gene_to_protein = bio_kg.relations["codes_for"]
        >>> protein_to_disease = bio_kg.relations["associated_with"]
        >>> gene_to_disease = gene_to_protein >> protein_to_disease
    """

    def __init__(self, name: str, description: str = ""):
        """
        Create a new relational olog.

        Args:
            name: Name of the olog
            description: Optional description of what this olog represents
        """
        self.name = name
        self.description = description
        self.types: Dict[str, DataType] = {}
        self.relations: Dict[str, RelationalMorphism] = {}
        self._ontology_uris: Dict[str, str] = {}  # Map type names to URIs

    def add_type(
        self,
        name: str,
        py_type=None,
        uri: str = "",
        namespace: str = "",
        description: str = ""
    ) -> DataType:
        """
        Add an ontological type to the olog.

        Args:
            name: Type name (e.g., "Gene", "Disease")
            py_type: Python type for runtime validation
            uri: Ontology URI (e.g., "http://purl.obolibrary.org/obo/SO_0000704")
            namespace: Ontology namespace (e.g., "GO", "DO", "OMOP")
            description: Human-readable description

        Returns:
            DataType object

        Examples:
            >>> olog = RelationalOlog("Biomedical")
            >>>
            >>> # Add type from Gene Ontology
            >>> olog.add_type(
            ...     "Gene",
            ...     dict,
            ...     uri="http://purl.obolibrary.org/obo/SO_0000704",
            ...     namespace="SO",
            ...     description="A region (or regions) that includes all of the sequence elements necessary to encode a functional transcript"
            ... )
        """
        type_obj = DataType(name, py_type)

        # Store metadata
        if uri:
            self._ontology_uris[name] = uri

        self.types[name] = type_obj
        return type_obj

    def add_relation(
        self,
        name: str,
        source: str,
        target: str,
        cardinality: Cardinality = Cardinality.MANY_TO_MANY,
        relation_type: RelationType = RelationType.RELATIONAL,
        description: str = ""
    ) -> RelationalMorphism:
        """
        Add a relation between two types.

        Args:
            name: Relation name (e.g., "associated_with", "codes_for")
            source: Source type name
            target: Target type name
            cardinality: Cardinality constraint
            relation_type: Type of relation
            description: Human-readable description

        Returns:
            RelationalMorphism representing the relation

        Raises:
            ValueError: If source or target types don't exist

        Examples:
            >>> olog = RelationalOlog("Biomedical")
            >>> olog.add_type("Gene", dict)
            >>> olog.add_type("Protein", dict)
            >>>
            >>> # Gene → Protein (one gene can code for many proteins)
            >>> olog.add_relation(
            ...     "codes_for",
            ...     "Gene",
            ...     "Protein",
            ...     cardinality=Cardinality.ONE_TO_MANY,
            ...     description="Gene codes for protein product"
            ... )
        """
        if source not in self.types:
            raise ValueError(f"Source type '{source}' not found. Add it with add_type() first.")

        if target not in self.types:
            raise ValueError(f"Target type '{target}' not found. Add it with add_type() first.")

        relation = RelationalMorphism(
            name=name,
            dom=self.types[source],
            cod=self.types[target],
            cardinality=cardinality,
            relation_type=relation_type,
        )

        self.relations[name] = relation
        return relation

    def compose(self, *relation_names: str) -> RelationalMorphism:
        """
        Compose a sequence of relations.

        This is the core power of relational ologs: complex queries
        can be expressed as compositions of simple relations.

        Args:
            *relation_names: Names of relations to compose (in order)

        Returns:
            Composed RelationalMorphism

        Raises:
            ValueError: If fewer than 2 relations provided
            KeyError: If relation name not found
            TypeError: If relations don't compose (type mismatch)

        Examples:
            >>> # Gene → Protein → Disease
            >>> gene_to_disease = olog.compose("codes_for", "associated_with")
            >>>
            >>> # Multi-hop query
            >>> influence_chain = olog.compose(
            ...     "funds",
            ...     "sponsors",
            ...     "derives_from"
            ... )
        """
        if len(relation_names) < 2:
            raise ValueError("Need at least 2 relations to compose")

        # Get first relation
        result = self.relations[relation_names[0]]

        # Compose with remaining relations
        for name in relation_names[1:]:
            if name not in self.relations:
                raise KeyError(f"Relation '{name}' not found in olog '{self.name}'")

            result = result >> self.relations[name]

        return result

    def get_all_paths(self, source: str, target: str, max_length: int = 3) -> List[List[str]]:
        """
        Find all relational paths from source to target type.

        This is useful for discovering implicit relationships and
        generating complex queries.

        Args:
            source: Source type name
            target: Target type name
            max_length: Maximum path length to search

        Returns:
            List of paths, where each path is a list of relation names

        Note:
            This performs a breadth-first search through the relation graph.
            For large knowledge graphs, you may want to limit max_length.

        Examples:
            >>> # Find all paths from Gene to Disease
            >>> paths = olog.get_all_paths("Gene", "Disease", max_length=3)
            >>> # Might return:
            >>> # [
            >>> #   ["associated_with"],  # Direct relation
            >>> #   ["codes_for", "associated_with"],  # Via protein
            >>> # ]
        """
        if source not in self.types or target not in self.types:
            return []

        paths: List[List[str]] = []

        # BFS to find paths
        queue: List[tuple[str, List[str]]] = [(source, [])]
        visited = set()

        while queue:
            current_type, path = queue.pop(0)

            if len(path) >= max_length:
                continue

            # Check all relations from current type
            for rel_name, relation in self.relations.items():
                if str(relation.dom) == current_type:
                    new_path = path + [rel_name]
                    next_type = str(relation.cod)

                    # Found target?
                    if next_type == target:
                        paths.append(new_path)
                    else:
                        # Add to queue if not visited
                        state = (next_type, tuple(new_path))
                        if state not in visited:
                            visited.add(state)
                            queue.append((next_type, new_path))

        return paths

    def to_first_order_logic(self) -> str:
        """
        Convert the olog to first-order logic representation.

        This uses the regular logic fragment (∧, ⊤, ∃) corresponding
        to bicategories of relations.

        Returns:
            First-order logic statements as string

        Examples:
            >>> olog = RelationalOlog("Simple")
            >>> olog.add_type("Gene", dict)
            >>> olog.add_type("Protein", dict)
            >>> olog.add_relation("codes_for", "Gene", "Protein")
            >>>
            >>> fol = olog.to_first_order_logic()
            >>> # Returns something like:
            >>> # ∃x. Gene(x)
            >>> # ∃x. Protein(x)
            >>> # ∀x,y. codes_for(x,y) → Gene(x) ∧ Protein(y)
        """
        statements = []

        # Add type declarations
        for type_name in self.types:
            statements.append(f"∃x. {type_name}(x)")

        # Add relation declarations
        for rel_name, rel in self.relations.items():
            dom_name = rel.dom.name
            cod_name = rel.cod.name
            statements.append(
                f"∀x,y. {rel_name}(x,y) → {dom_name}(x) ∧ {cod_name}(y)"
            )

        return "\n".join(statements)

    def __repr__(self) -> str:
        """String representation."""
        type_count = len(self.types)
        rel_count = len(self.relations)
        return f"RelationalOlog('{self.name}', {type_count} types, {rel_count} relations)"
