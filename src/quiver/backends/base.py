"""
Base backend interface for universal query compilation and execution.

This module defines the abstract Backend interface that all backend adapters
must implement to support the universal query interface.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, Tuple, List, Union
from dataclasses import dataclass, field


@dataclass
class SchemaMapping:
    """
    Schema mapping configuration for a backend.

    Maps Quiver types and relations to backend-specific schema elements
    (tables, collections, node labels, etc.).

    Example:
        >>> from quiver.core.types import DataType
        >>>
        >>> Gene = DataType("Gene", dict)
        >>> Protein = DataType("Protein", dict)
        >>>
        >>> mapping = SchemaMapping(
        ...     type_to_table={
        ...         Gene: "genes",
        ...         Protein: "proteins"
        ...     },
        ...     relation_to_join={
        ...         "codes_for": JoinSpec(
        ...             table="gene_protein",
        ...             source_key="gene_id",
        ...             target_key="protein_id"
        ...         )
        ...     }
        ... )
    """

    # Map DataType → table/collection/node label name
    type_to_table: Dict[Any, str] = field(default_factory=dict)

    # Map relation name → join specification
    # Value can be:
    #  - JoinSpec for junction table joins
    #  - str for direct foreign key column name
    #  - Tuple[str, str, str] for (junction_table, source_key, target_key)
    relation_to_join: Dict[str, Union[str, Tuple[str, str, str], "JoinSpec"]] = field(
        default_factory=dict
    )

    # Map DataType → primary key column name (default: "id")
    type_to_primary_key: Dict[Any, str] = field(default_factory=dict)

    # Default primary key column name
    default_primary_key: str = "id"

    def get_table_name(self, type_obj: Any) -> str:
        """Get table name for a type."""
        if type_obj in self.type_to_table:
            return self.type_to_table[type_obj]
        # Default: lowercase type name + 's'
        return f"{type_obj.name.lower()}s"

    def get_primary_key(self, type_obj: Any) -> str:
        """Get primary key column name for a type."""
        if type_obj in self.type_to_primary_key:
            return self.type_to_primary_key[type_obj]
        return self.default_primary_key


@dataclass
class JoinSpec:
    """
    Specification for how to join two tables.

    Attributes:
        table: Junction table name (for many-to-many) or None for direct FK
        source_key: Column name in junction table for source FK
        target_key: Column name in junction table for target FK
        source_table_key: Optional column name in source table (default: id)
        target_table_key: Optional column name in target table (default: id)
    """

    table: Optional[str] = None
    source_key: str = "source_id"
    target_key: str = "target_id"
    source_table_key: str = "id"
    target_table_key: str = "id"


class Backend(ABC):
    """
    Abstract backend interface for query compilation and execution.

    Backends compile relational morphisms to backend-specific query languages
    and execute them against the underlying data store.

    Example:
        >>> class MyBackend(Backend):
        ...     def compile(self, morphism):
        ...         # Compile morphism to query string
        ...         return query_string
        ...
        ...     def execute(self, morphism, input_data):
        ...         # Execute query and return results
        ...         return results
        ...
        ...     def supports(self, operation):
        ...         # Check if operation is supported
        ...         return True
    """

    def __init__(self, schema_mapping: Optional[SchemaMapping] = None):
        """
        Initialize backend.

        Args:
            schema_mapping: Optional schema mapping configuration.
        """
        self.schema_mapping = schema_mapping or SchemaMapping()

    @abstractmethod
    def compile(self, morphism: Any) -> str:
        """
        Compile a relational morphism to backend query language.

        Args:
            morphism: RelationalMorphism to compile.

        Returns:
            Query string in backend-specific language.

        Raises:
            CompilationError: If morphism cannot be compiled to this backend.

        Example:
            >>> backend = PostgreSQLBackend()
            >>> sql = backend.compile(gene_to_protein >> protein_to_disease)
            >>> print(sql)
            SELECT d.* FROM genes g
            JOIN gene_protein gp ON g.id = gp.gene_id
            JOIN protein_disease pd ON gp.protein_id = pd.protein_id
            JOIN diseases d ON pd.disease_id = d.id
        """
        pass

    @abstractmethod
    def execute(self, morphism: Any, input_data: Any) -> Any:
        """
        Execute a relational morphism against the backend.

        Args:
            morphism: RelationalMorphism to execute.
            input_data: Input data to the morphism.

        Returns:
            Query results.

        Raises:
            ExecutionError: If query execution fails.

        Example:
            >>> backend = PostgreSQLBackend(connection_string="...")
            >>> results = backend.execute(gene_to_disease, "BRCA1")
            >>> print(results)
            [{"disease_id": 1, "name": "Breast Cancer"}, ...]
        """
        pass

    @abstractmethod
    def supports(self, operation: str) -> bool:
        """
        Check if backend supports a specific operation.

        Args:
            operation: Operation name (e.g., "intersection", "union", "filter").

        Returns:
            True if operation is supported natively by backend.

        Example:
            >>> backend = PostgreSQLBackend()
            >>> backend.supports("intersection")  # True (INTERSECT)
            >>> backend.supports("union")  # True (UNION)
        """
        pass

    def connect(self, **kwargs) -> None:
        """
        Connect to backend data store.

        Args:
            **kwargs: Backend-specific connection parameters.

        Raises:
            ConnectionError: If connection fails.
        """
        pass

    def disconnect(self) -> None:
        """Disconnect from backend data store."""
        pass

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()


class CompilationError(Exception):
    """Raised when a morphism cannot be compiled to backend query language."""

    pass


class ExecutionError(Exception):
    """Raised when query execution fails."""

    pass
