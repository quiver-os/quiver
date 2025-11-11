"""
OWL Ontology Integration with Relational Ologs

Bridges OWL/OBO ontologies (via owlready2) with Quiver's relational ologs,
enabling compositional queries over standard biomedical ontologies.

This combines:
- owlready2's OWL reasoning and loading
- Relational ologs' compositional queries
- Quiver's automatic optimization
"""

from typing import Optional, List, Dict, Any
import logging

from quiver.core.types import DataType
from quiver.experimental.relations.olog import RelationalOlog
from quiver.experimental.relations.morphism import (
    RelationalMorphism,
    Cardinality,
    RelationType,
)

# Optional import - owlready2 may not be installed
try:
    from owlready2 import get_ontology, World, Thing, ObjectProperty
    OWLREADY2_AVAILABLE = True
except ImportError:
    OWLREADY2_AVAILABLE = False
    get_ontology = None
    World = None
    Thing = None
    ObjectProperty = None

logger = logging.getLogger(__name__)


class OWLRelationalOlog(RelationalOlog):
    """
    Relational olog backed by OWL ontology.

    Loads OWL/OBO ontologies via owlready2, then wraps classes and properties
    as Quiver types and RelationalMorphisms. This enables:

    1. Loading standard ontologies (GO, DO, OMOP, etc.)
    2. OWL reasoning (classification, consistency)
    3. Compositional queries via >> operator
    4. Automatic query optimization
    5. Type-safe composition

    Examples:
        >>> # Load Gene Ontology
        >>> go_kg = OWLRelationalOlog.from_file(
        ...     "GO",
        ...     "gene_ontology.obo",
        ...     format="obo"
        ... )
        >>>
        >>> # Add classes as types
        >>> go_kg.add_owl_classes(["biological_process", "molecular_function"])
        >>>
        >>> # Add properties as relations
        >>> go_kg.add_owl_properties(["part_of", "regulates"])
        >>>
        >>> # Run OWL reasoner
        >>> go_kg.reason()
        >>>
        >>> # Now use Quiver's compositional queries!
        >>> query = go_kg.compose("part_of", "regulates")
        >>> result = query.execute(data)
    """

    def __init__(
        self,
        name: str,
        owl_iri: Optional[str] = None,
        description: str = "",
        world: Optional[Any] = None,
    ):
        """
        Create an OWL-backed relational olog.

        Args:
            name: Name of the olog
            owl_iri: IRI of the OWL ontology to load
            description: Description of the olog
            world: Optional owlready2 World (for multiple ontologies)

        Raises:
            ImportError: If owlready2 is not installed
        """
        if not OWLREADY2_AVAILABLE:
            raise ImportError(
                "owlready2 is required for OWL integration. "
                "Install with: pip install 'quiver[ontology]'"
            )

        super().__init__(name, description)

        # Create owlready2 world
        self.world = world or World()
        self.owl = None
        self._owl_classes: Dict[str, Any] = {}  # Map label -> OWL class
        self._owl_properties: Dict[str, Any] = {}  # Map label -> OWL property

        # Load ontology if IRI provided
        if owl_iri:
            self.load_owl(owl_iri)

    def load_owl(self, iri: str, format: str = "rdfxml") -> None:
        """
        Load an OWL ontology from IRI or file.

        Args:
            iri: IRI or file path of the ontology
            format: Format (rdfxml, obo, etc.)

        Examples:
            >>> olog = OWLRelationalOlog("GO")
            >>> olog.load_owl("http://purl.obolibrary.org/obo/go.owl")
            >>>
            >>> # Or from local file
            >>> olog.load_owl("file://gene_ontology.obo", format="obo")
        """
        logger.info(f"Loading OWL ontology from {iri}...")

        self.owl = get_ontology(iri).load()

        # Index classes by label
        for cls in self.owl.classes():
            labels = cls.label if hasattr(cls, 'label') else []
            if labels:
                self._owl_classes[labels[0]] = cls
            # Also index by name as fallback
            self._owl_classes[cls.name] = cls

        # Index properties by label
        for prop in self.owl.object_properties():
            labels = prop.label if hasattr(prop, 'label') else []
            if labels:
                self._owl_properties[labels[0]] = prop
            # Also index by name as fallback
            self._owl_properties[prop.name] = prop

        logger.info(
            f"Loaded {len(self._owl_classes)} classes and "
            f"{len(self._owl_properties)} properties"
        )

    @classmethod
    def from_file(
        cls,
        name: str,
        file_path: str,
        format: str = "rdfxml",
        description: str = ""
    ) -> "OWLRelationalOlog":
        """
        Create an OWL relational olog from a file.

        Args:
            name: Name of the olog
            file_path: Path to OWL/OBO file
            format: File format (rdfxml, obo, turtle, etc.)
            description: Description of the olog

        Returns:
            OWLRelationalOlog instance

        Examples:
            >>> go_kg = OWLRelationalOlog.from_file(
            ...     "GO",
            ...     "data/gene_ontology.obo",
            ...     format="obo"
            ... )
        """
        olog = cls(name, description=description)
        olog.load_owl(f"file://{file_path}", format=format)
        return olog

    def add_owl_class(self, class_label: str, type_name: Optional[str] = None) -> DataType:
        """
        Add an OWL class as a Quiver type.

        Args:
            class_label: Label or name of the OWL class
            type_name: Optional custom name (default: use label)

        Returns:
            DataType representing the OWL class

        Raises:
            KeyError: If class not found in ontology

        Examples:
            >>> olog.add_owl_class("biological_process")
            >>> olog.add_owl_class("GO_0008150", type_name="BiologicalProcess")
        """
        if class_label not in self._owl_classes:
            raise KeyError(
                f"OWL class '{class_label}' not found. "
                f"Available: {list(self._owl_classes.keys())[:10]}..."
            )

        owl_class = self._owl_classes[class_label]

        # Extract metadata
        uri = owl_class.iri
        comment = owl_class.comment[0] if hasattr(owl_class, 'comment') and owl_class.comment else ""

        # Use custom name or label
        name = type_name or class_label

        return self.add_type(
            name,
            dict,  # Runtime type
            uri=uri,
            description=comment
        )

    def add_owl_classes(self, class_labels: List[str]) -> List[DataType]:
        """
        Add multiple OWL classes as types.

        Args:
            class_labels: List of class labels to add

        Returns:
            List of created DataTypes

        Examples:
            >>> olog.add_owl_classes([
            ...     "biological_process",
            ...     "molecular_function",
            ...     "cellular_component"
            ... ])
        """
        return [self.add_owl_class(label) for label in class_labels]

    def add_owl_property(
        self,
        property_label: str,
        relation_name: Optional[str] = None,
        cardinality: Optional[Cardinality] = None
    ) -> RelationalMorphism:
        """
        Add an OWL object property as a relational morphism.

        Args:
            property_label: Label or name of the OWL property
            relation_name: Optional custom name (default: use label)
            cardinality: Optional cardinality (default: infer from OWL)

        Returns:
            RelationalMorphism representing the property

        Raises:
            KeyError: If property not found
            ValueError: If property lacks domain or range

        Examples:
            >>> olog.add_owl_property("part_of")
            >>> olog.add_owl_property(
            ...     "regulates",
            ...     cardinality=Cardinality.MANY_TO_MANY
            ... )
        """
        if property_label not in self._owl_properties:
            raise KeyError(
                f"OWL property '{property_label}' not found. "
                f"Available: {list(self._owl_properties.keys())[:10]}..."
            )

        owl_prop = self._owl_properties[property_label]

        # Extract domain and range
        domain_classes = owl_prop.domain if hasattr(owl_prop, 'domain') else []
        range_classes = owl_prop.range if hasattr(owl_prop, 'range') else []

        if not domain_classes or not range_classes:
            raise ValueError(
                f"Property '{property_label}' lacks domain or range. "
                f"Domain: {domain_classes}, Range: {range_classes}"
            )

        # Get first domain and range
        domain_class = domain_classes[0]
        range_class = range_classes[0]

        # Get labels
        domain_label = (
            domain_class.label[0] if hasattr(domain_class, 'label') and domain_class.label
            else domain_class.name
        )
        range_label = (
            range_class.label[0] if hasattr(range_class, 'label') and range_class.label
            else range_class.name
        )

        # Ensure types exist
        if domain_label not in self.types:
            self.add_owl_class(domain_label)
        if range_label not in self.types:
            self.add_owl_class(range_label)

        # Infer cardinality if not provided
        if cardinality is None:
            cardinality = self._infer_cardinality(owl_prop)

        # Use custom name or label
        name = relation_name or property_label

        return self.add_relation(
            name,
            domain_label,
            range_label,
            cardinality=cardinality
        )

    def add_owl_properties(self, property_labels: List[str]) -> List[RelationalMorphism]:
        """
        Add multiple OWL properties as relations.

        Args:
            property_labels: List of property labels to add

        Returns:
            List of created RelationalMorphisms

        Examples:
            >>> olog.add_owl_properties(["part_of", "regulates", "has_part"])
        """
        return [self.add_owl_property(label) for label in property_labels]

    def _infer_cardinality(self, owl_property: Any) -> Cardinality:
        """
        Infer cardinality from OWL property characteristics.

        Args:
            owl_property: owlready2 ObjectProperty

        Returns:
            Inferred Cardinality

        Rules:
        - Functional property → MANY_TO_ONE
        - Inverse functional → ONE_TO_MANY
        - Both → ONE_TO_ONE
        - Neither → MANY_TO_MANY
        """
        is_functional = isinstance(owl_property, type) and issubclass(
            owl_property, ObjectProperty
        )

        # Check for functional characteristics
        # Note: This is simplified - full implementation would check
        # FunctionalProperty and InverseFunctionalProperty
        if hasattr(owl_property, 'is_functional_for'):
            inverse_prop = (
                owl_property.inverse_property
                if hasattr(owl_property, 'inverse_property')
                else None
            )

            if inverse_prop and hasattr(inverse_prop, 'is_functional_for'):
                return Cardinality.ONE_TO_ONE

            return Cardinality.MANY_TO_ONE

        # Default: many-to-many (most general)
        return Cardinality.MANY_TO_MANY

    def reason(self, reasoner: str = "Pellet") -> None:
        """
        Run OWL reasoner to infer new facts.

        Args:
            reasoner: Reasoner to use (Pellet, HermiT, etc.)

        Examples:
            >>> olog.reason()  # Run Pellet reasoner
            >>> olog.reason("HermiT")  # Use HermiT instead
        """
        if not self.owl:
            raise ValueError("No ontology loaded - call load_owl() first")

        logger.info(f"Running {reasoner} reasoner...")
        self.owl.world.sync_reasoner(reasoner=reasoner)
        logger.info("Reasoning complete")

    def get_owl_class(self, type_name: str) -> Optional[Any]:
        """
        Get the underlying OWL class for a type.

        Args:
            type_name: Name of the type

        Returns:
            OWL class or None if not found
        """
        return self._owl_classes.get(type_name)

    def get_owl_property(self, relation_name: str) -> Optional[Any]:
        """
        Get the underlying OWL property for a relation.

        Args:
            relation_name: Name of the relation

        Returns:
            OWL property or None if not found
        """
        return self._owl_properties.get(relation_name)

    def __repr__(self) -> str:
        """String representation."""
        owl_info = f", OWL: {len(self._owl_classes)} classes" if self.owl else ""
        return f"OWLRelationalOlog('{self.name}', {len(self.types)} types, {len(self.relations)} relations{owl_info})"
