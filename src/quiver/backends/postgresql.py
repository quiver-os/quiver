"""
PostgreSQL backend adapter.

Compiles relational morphisms to SQL and executes them against PostgreSQL databases.
"""

from typing import Any, Dict, List, Optional, Set, Union
import warnings

from .base import Backend, SchemaMapping, JoinSpec, CompilationError, ExecutionError

# Optional psycopg2 import
try:
    import psycopg2
    import psycopg2.extras
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False


class PostgreSQLBackend(Backend):
    """
    PostgreSQL backend for universal query interface.

    Compiles relational morphisms to SQL and executes them against PostgreSQL.

    Features:
    - Sequential composition → JOIN
    - Intersection → INTERSECT
    - Union → UNION
    - Filter → WHERE (using expression trees)
    - Identity → no-op
    - Reverse → swapped columns

    Example:
        >>> from quiver.backends import PostgreSQLBackend, SchemaMapping
        >>> from quiver.query import Q
        >>>
        >>> # Configure schema mapping
        >>> mapping = SchemaMapping(
        ...     type_to_table={
        ...         Gene: "genes",
        ...         Protein: "proteins",
        ...         Disease: "diseases"
        ...     },
        ...     relation_to_join={
        ...         "codes_for": ("gene_protein", "gene_id", "protein_id"),
        ...         "associated_with": ("protein_disease", "protein_id", "disease_id")
        ...     }
        ... )
        >>>
        >>> # Create backend
        >>> backend = PostgreSQLBackend(
        ...     schema_mapping=mapping,
        ...     connection_string="postgresql://user:pass@localhost/db"
        ... )
        >>>
        >>> # Compile query
        >>> query = (
        ...     Filter(Gene, Q.chromosome == "17") >>
        ...     codes_for >>
        ...     associated_with
        ... )
        >>> sql = backend.compile(query)
        >>> print(sql)
        >>>
        >>> # Execute query
        >>> results = backend.execute(query, {"gene_id": "BRCA1"})
    """

    def __init__(
        self,
        schema_mapping: Optional[SchemaMapping] = None,
        connection_string: Optional[str] = None,
        **connection_params
    ):
        """
        Initialize PostgreSQL backend.

        Args:
            schema_mapping: Schema mapping configuration.
            connection_string: PostgreSQL connection string (psycopg2 format).
            **connection_params: Alternative connection parameters
                (host, port, database, user, password).
        """
        super().__init__(schema_mapping)
        self.connection_string = connection_string
        self.connection_params = connection_params
        self.connection = None
        self._query_counter = 0  # For generating unique aliases

    def connect(self, **kwargs) -> None:
        """Connect to PostgreSQL database."""
        if not HAS_PSYCOPG2:
            warnings.warn(
                "psycopg2 not installed. Backend can compile queries but not execute them. "
                "Install with: pip install psycopg2-binary"
            )
            return

        try:
            if self.connection_string:
                self.connection = psycopg2.connect(self.connection_string, **kwargs)
            else:
                self.connection = psycopg2.connect(**{**self.connection_params, **kwargs})
        except Exception as e:
            raise ConnectionError(f"Failed to connect to PostgreSQL: {e}")

    def disconnect(self) -> None:
        """Disconnect from PostgreSQL database."""
        if self.connection:
            self.connection.close()
            self.connection = None

    def supports(self, operation: str) -> bool:
        """Check if PostgreSQL supports an operation natively."""
        supported = {
            "composition",
            "intersection",
            "union",
            "filter",
            "identity",
            "reverse",
        }
        return operation in supported

    def compile(self, morphism: Any) -> str:
        """
        Compile relational morphism to SQL.

        Args:
            morphism: RelationalMorphism to compile.

        Returns:
            SQL query string.

        Raises:
            CompilationError: If morphism cannot be compiled.
        """
        # Import here to avoid circular dependency
        from quiver.experimental.relations import (
            RelationalMorphism,
            IntersectionMorphism,
            UnionMorphism,
            Identity,
            Filter,
        )
        from quiver.experimental.relations.backends.memory import (
            InMemoryRelationalMorphism
        )

        # Reset query counter for fresh aliases
        self._query_counter = 0

        if isinstance(morphism, Identity):
            return self._compile_identity(morphism)

        elif isinstance(morphism, Filter):
            return self._compile_filter(morphism)

        elif isinstance(morphism, InMemoryRelationalMorphism):
            return self._compile_base_relation(morphism)

        elif isinstance(morphism, IntersectionMorphism):
            return self._compile_intersection(morphism)

        elif isinstance(morphism, UnionMorphism):
            return self._compile_union(morphism)

        elif hasattr(morphism, 'left') and hasattr(morphism, 'right'):
            # DisCoPy composition or similar composite morphism
            return self._compile_composition(morphism)

        elif isinstance(morphism, RelationalMorphism):
            # Generic RelationalMorphism - treat as direct relation
            # This handles compositions that have been flattened
            return self._compile_generic_relation(morphism)

        else:
            raise CompilationError(
                f"Cannot compile {type(morphism).__name__} to SQL. "
                f"Supported types: Identity, Filter, InMemoryRelationalMorphism, "
                f"Composition (>>), IntersectionMorphism, UnionMorphism, RelationalMorphism"
            )

    def _next_alias(self, prefix: str = "t") -> str:
        """Generate next table alias."""
        self._query_counter += 1
        return f"{prefix}{self._query_counter}"

    def _compile_identity(self, morphism: Any) -> str:
        """Compile identity to SQL (SELECT with no joins)."""
        table = self.schema_mapping.get_table_name(morphism.dom)
        pk = self.schema_mapping.get_primary_key(morphism.dom)

        return f"SELECT {table}.* FROM {table}"

    def _compile_filter(self, morphism: Any) -> str:
        """Compile filter to SQL WHERE clause."""
        table = self.schema_mapping.get_table_name(morphism.dom)
        alias = self._next_alias(table[0])

        # Check if filter can compile
        if not morphism.can_compile():
            raise CompilationError(
                f"Filter has non-compilable predicate (Python function). "
                f"Use expression trees (Q.field == value) for backend compilation."
            )

        # Compile filter expression to SQL
        where_clause = morphism.compile_sql(alias)

        return f"SELECT {alias}.* FROM {table} {alias} WHERE {where_clause}"

    def _compile_generic_relation(self, morphism: Any) -> str:
        """Compile a generic RelationalMorphism to SQL.

        This handles morphisms that don't have special compilation logic,
        including flattened compositions.
        """
        # Get table names from domain and codomain
        source_table = self.schema_mapping.get_table_name(morphism.dom)
        target_table = self.schema_mapping.get_table_name(morphism.cod)

        # Try to find a join spec
        join_spec = self.schema_mapping.relation_to_join.get(morphism.name)

        if join_spec is None:
            # Default: assume junction table
            join_spec = (
                f"{source_table}_{target_table}",
                f"{source_table[:-1]}_id",
                f"{target_table[:-1]}_id"
            )

        # Normalize to JoinSpec
        if isinstance(join_spec, tuple):
            join_spec = JoinSpec(
                table=join_spec[0],
                source_key=join_spec[1],
                target_key=join_spec[2]
            )

        # Generate query
        source_alias = self._next_alias(source_table[0])
        target_alias = self._next_alias(target_table[0])

        if join_spec.table:
            # Junction table join
            junction_alias = self._next_alias("j")
            return f"""
                SELECT {target_alias}.*
                FROM {source_table} {source_alias}
                JOIN {join_spec.table} {junction_alias}
                  ON {source_alias}.{join_spec.source_table_key} = {junction_alias}.{join_spec.source_key}
                JOIN {target_table} {target_alias}
                  ON {junction_alias}.{join_spec.target_key} = {target_alias}.{join_spec.target_table_key}
            """.strip()
        else:
            # Direct foreign key join
            return f"""
                SELECT {target_alias}.*
                FROM {source_table} {source_alias}
                JOIN {target_table} {target_alias}
                  ON {source_alias}.{join_spec.source_key} = {target_alias}.{join_spec.target_key}
            """.strip()

    def _compile_base_relation(self, morphism: Any) -> str:
        """Compile base relation to SQL."""
        # Get table names
        source_table = self.schema_mapping.get_table_name(morphism.dom)
        target_table = self.schema_mapping.get_table_name(morphism.cod)

        # Get join specification
        relation_name = morphism.name
        join_spec = self.schema_mapping.relation_to_join.get(relation_name)

        if join_spec is None:
            # Default: assume junction table named "{source}_{target}"
            join_spec = (
                f"{source_table}_{target_table}",
                f"{source_table[:-1]}_id",  # Remove 's' and add '_id'
                f"{target_table[:-1]}_id"
            )

        # Normalize join_spec to JoinSpec object
        if isinstance(join_spec, str):
            # Direct foreign key
            join_spec = JoinSpec(table=None, source_key=join_spec, target_key="id")
        elif isinstance(join_spec, tuple):
            # Tuple format: (junction_table, source_key, target_key)
            join_spec = JoinSpec(
                table=join_spec[0],
                source_key=join_spec[1],
                target_key=join_spec[2]
            )

        # Generate aliases
        source_alias = self._next_alias(source_table[0])
        target_alias = self._next_alias(target_table[0])

        if join_spec.table:
            # Junction table join
            junction_alias = self._next_alias("j")
            return f"""
                SELECT {target_alias}.*
                FROM {source_table} {source_alias}
                JOIN {join_spec.table} {junction_alias}
                  ON {source_alias}.{join_spec.source_table_key} = {junction_alias}.{join_spec.source_key}
                JOIN {target_table} {target_alias}
                  ON {junction_alias}.{join_spec.target_key} = {target_alias}.{join_spec.target_table_key}
            """.strip()
        else:
            # Direct foreign key join
            return f"""
                SELECT {target_alias}.*
                FROM {source_table} {source_alias}
                JOIN {target_table} {target_alias}
                  ON {source_alias}.{join_spec.source_key} = {target_alias}.{join_spec.target_key}
            """.strip()

    def _compile_composition(self, morphism: Any) -> str:
        """Compile sequential composition to SQL with chained JOINs."""
        from quiver.experimental.relations.backends.memory import (
            InMemoryRelationalMorphism
        )
        import re

        # Flatten composition into a list of morphisms
        chain = self._flatten_composition(morphism)

        # Separate filters from relations
        filters = [m for m in chain if isinstance(m, Filter)]
        relations = [m for m in chain if isinstance(m, InMemoryRelationalMorphism)]

        if not relations:
            # No relations, just compile normally
            return self.compile(morphism.left)

        # Build chained JOIN query
        if len(relations) == 1:
            # Single relation with optional filters
            base_sql = self._compile_base_relation(relations[0])

            if filters:
                # Extract source table alias
                aliases = re.findall(r'\b[a-z]\d+\b', base_sql)
                if aliases and filters[0].can_compile():
                    source_alias = aliases[0]
                    filter_conditions = [f.compile_sql(source_alias) for f in filters if f.can_compile()]
                    if filter_conditions:
                        where_clause = " AND ".join(filter_conditions)
                        return f"{base_sql}\nWHERE {where_clause}"

            return base_sql

        # Multiple relations: build a proper chained JOIN
        # Start with first relation's source table
        first_rel = relations[0]
        source_table = self.schema_mapping.get_table_name(first_rel.dom)
        target_table = self.schema_mapping.get_table_name(relations[-1].cod)

        # Build the FROM clause and JOINs
        source_alias = self._next_alias(source_table[0])
        from_clause = f"FROM {source_table} {source_alias}"
        join_clauses = []

        current_alias = source_alias

        for i, rel in enumerate(relations):
            # Get join spec for this relation
            join_spec = self.schema_mapping.relation_to_join.get(rel.name)

            if join_spec is None:
                # Default join spec
                src_table = self.schema_mapping.get_table_name(rel.dom)
                tgt_table = self.schema_mapping.get_table_name(rel.cod)
                join_spec = (
                    f"{src_table}_{tgt_table}",
                    f"{src_table[:-1]}_id",
                    f"{tgt_table[:-1]}_id"
                )

            # Normalize to JoinSpec
            if isinstance(join_spec, tuple):
                join_spec = JoinSpec(
                    table=join_spec[0],
                    source_key=join_spec[1],
                    target_key=join_spec[2]
                )

            if join_spec.table:
                # Junction table join
                junction_alias = self._next_alias("j")
                intermediate_table = self.schema_mapping.get_table_name(rel.cod)
                intermediate_alias = self._next_alias(intermediate_table[0])

                # Join to junction table
                join_clauses.append(
                    f"JOIN {join_spec.table} {junction_alias} "
                    f"ON {current_alias}.{join_spec.source_table_key} = {junction_alias}.{join_spec.source_key}"
                )

                # Join to target table
                join_clauses.append(
                    f"JOIN {intermediate_table} {intermediate_alias} "
                    f"ON {junction_alias}.{join_spec.target_key} = {intermediate_alias}.{join_spec.target_table_key}"
                )

                current_alias = intermediate_alias

        # Build final SELECT
        final_alias = current_alias
        select_clause = f"SELECT {final_alias}.*"

        # Combine all parts
        sql = f"{select_clause}\n{from_clause}\n" + "\n".join(join_clauses)

        # Add WHERE clause for filters
        if filters:
            filter_conditions = [f.compile_sql(source_alias) for f in filters if f.can_compile()]
            if filter_conditions:
                where_clause = " AND ".join(filter_conditions)
                sql = f"{sql}\nWHERE {where_clause}"

        return sql.strip()

    def _flatten_composition(self, morphism: Any) -> list:
        """Flatten a composition into a list of morphisms."""
        if hasattr(morphism, 'left') and hasattr(morphism, 'right'):
            # Recursive: flatten left and right
            left_chain = self._flatten_composition(morphism.left)
            right_chain = self._flatten_composition(morphism.right)
            return left_chain + right_chain
        else:
            # Base case: single morphism
            return [morphism]

    def _compile_intersection(self, morphism: Any) -> str:
        """Compile intersection to SQL INTERSECT."""
        left_sql = self.compile(morphism.left)
        right_sql = self.compile(morphism.right)

        return f"""
            {left_sql}
            INTERSECT
            {right_sql}
        """.strip()

    def _compile_union(self, morphism: Any) -> str:
        """Compile union to SQL UNION."""
        left_sql = self.compile(morphism.left)
        right_sql = self.compile(morphism.right)

        return f"""
            {left_sql}
            UNION
            {right_sql}
        """.strip()

    def execute(self, morphism: Any, input_data: Any = None) -> List[Dict[str, Any]]:
        """
        Execute compiled query against PostgreSQL.

        Args:
            morphism: RelationalMorphism to execute.
            input_data: Optional input data (not used in current implementation).

        Returns:
            List of result dictionaries.

        Raises:
            ExecutionError: If query execution fails.
            RuntimeError: If psycopg2 not installed or not connected.
        """
        if not HAS_PSYCOPG2:
            raise RuntimeError(
                "psycopg2 not installed. Install with: pip install psycopg2-binary"
            )

        if not self.connection:
            raise RuntimeError(
                "Not connected to database. Call connect() or use as context manager."
            )

        try:
            # Compile query
            sql = self.compile(morphism)

            # Execute query
            with self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cursor:
                cursor.execute(sql)
                results = cursor.fetchall()

            # Convert to list of dicts
            return [dict(row) for row in results]

        except Exception as e:
            raise ExecutionError(f"Query execution failed: {e}\nSQL: {sql}")

    def explain(self, morphism: Any) -> str:
        """
        Get PostgreSQL query execution plan.

        Args:
            morphism: RelationalMorphism to explain.

        Returns:
            EXPLAIN output.
        """
        if not self.connection:
            raise RuntimeError("Not connected to database")

        sql = self.compile(morphism)
        explain_sql = f"EXPLAIN {sql}"

        with self.connection.cursor() as cursor:
            cursor.execute(explain_sql)
            return "\n".join(row[0] for row in cursor.fetchall())


# Alias for backward compatibility
PostgreSQL = PostgreSQLBackend
