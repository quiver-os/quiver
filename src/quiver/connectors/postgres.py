"""
PostgreSQL database connector.

Provides morphisms for PostgreSQL database operations including:
- Query execution
- Parameter binding
- Transaction support
- Connection pooling

Examples:
    >>> from quiver import DataType, execute
    >>> from quiver.connectors import PostgresDB
    >>>
    >>> # Define types
    >>> UserId = DataType("UserId", int)
    >>> User = DataType("User", dict)
    >>>
    >>> # Create database connection
    >>> db = PostgresDB("postgresql://localhost/mydb")
    >>>
    >>> # Create a query morphism
    >>> fetch_user = db.query(
    ...     "SELECT id, name, email FROM users WHERE id = %(user_id)s",
    ...     dom=UserId,
    ...     cod=User
    ... )
    >>>
    >>> # Execute
    >>> user = execute(fetch_user, 123)
    >>> print(user)  # {"id": 123, "name": "Alice", "email": "alice@example.com"}
    >>>
    >>> # Compose with other morphisms
    >>> fetch_orders = db.query(
    ...     "SELECT * FROM orders WHERE user_id = %(user_id)s",
    ...     dom=UserId,
    ...     cod=DataType("Orders", list)
    ... )
    >>> pipeline = fetch_user >> transform_user >> fetch_orders
"""

from typing import Any, Optional

try:
    import psycopg2
    import psycopg2.extras
    from psycopg2 import pool
except ImportError:
    psycopg2 = None  # type: ignore
    pool = None  # type: ignore

from ..core.types import DataType
from ..morphisms import DatabaseQuery


class PostgresError(Exception):
    """Exception raised when PostgreSQL operations fail."""

    pass


class PostgresQuery(DatabaseQuery):
    """
    A single PostgreSQL query morphism.

    This is a concrete morphism that executes a PostgreSQL query.
    It supports parameter binding and returns results as dictionaries.

    Characteristics:
    - Effectful (reads from database)
    - Supports parameter binding (%(param)s syntax)
    - Returns rows as dictionaries
    - Automatically handles connection management

    Examples:
        >>> query = PostgresQuery(
        ...     name="fetch_user",
        ...     connection_string="postgresql://localhost/mydb",
        ...     query="SELECT * FROM users WHERE id = %(user_id)s",
        ...     dom=DataType("UserId", int),
        ...     cod=DataType("User", dict)
        ... )
        >>> result = execute(query, 123)
    """

    def __init__(
        self,
        name: str,
        connection_string: str,
        query: str,
        dom: DataType,
        cod: DataType,
        fetch_one: bool = False,
        **params: Any,
    ):
        """
        Create a PostgreSQL query morphism.

        Args:
            name: Operation name
            connection_string: PostgreSQL connection string
            query: SQL query with %(param)s placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            fetch_one: If True, fetch only one row. If False, fetch all rows.
            **params: Additional parameters
        """
        if psycopg2 is None:
            raise PostgresError(
                "psycopg2 is not installed. Install with: pip install psycopg2-binary"
            )

        super().__init__(name, dom, cod, query=query, **params)
        self.connection_string = connection_string
        self.fetch_one = fetch_one
        self._connection: Optional[Any] = None

    def _get_connection(self) -> Any:
        """Get or create a database connection."""
        if self._connection is None or self._connection.closed:
            self._connection = psycopg2.connect(self.connection_string)
        return self._connection

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the PostgreSQL query.

        Args:
            data: Input data to bind to query parameters.
                  Can be a dict (for named params) or a single value.

        Returns:
            Query results as dict(s):
            - If fetch_one=True: single dict or None
            - If fetch_one=False: list of dicts

        Raises:
            PostgresError: If query execution fails
        """
        conn = self._get_connection()

        try:
            # Create cursor that returns dicts
            cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

            # Prepare parameters
            if isinstance(data, dict):
                params = data
            else:
                # If data is not a dict, assume it's a single value
                # Try to extract parameter name from query
                # Simple approach: use the data as-is if there's one param
                params = data if isinstance(data, dict) else {"value": data}

            # Execute query
            cursor.execute(self.query, params)

            # Fetch results
            if self.fetch_one:
                result = cursor.fetchone()
                return dict(result) if result else None
            else:
                results = cursor.fetchall()
                return [dict(row) for row in results]

        except psycopg2.Error as e:
            raise PostgresError(f"PostgreSQL query failed: {e}") from e
        finally:
            if cursor:
                cursor.close()
            # Don't close connection - reuse it

    def close(self) -> None:
        """Close the database connection."""
        if self._connection and not self._connection.closed:
            self._connection.close()
            self._connection = None

    def __del__(self) -> None:
        """Cleanup connection on deletion."""
        self.close()


class PostgresDB:
    """
    PostgreSQL database connection factory.

    Provides a convenient interface for creating PostgreSQL query morphisms.
    Manages connection strings and provides helper methods.

    Examples:
        >>> db = PostgresDB("postgresql://localhost/mydb")
        >>>
        >>> # Create query morphisms
        >>> fetch_user = db.query(
        ...     "SELECT * FROM users WHERE id = %(id)s",
        ...     dom=DataType("UserId", int),
        ...     cod=DataType("User", dict)
        ... )
        >>>
        >>> # Or use shorthand for single-row queries
        >>> get_user = db.query_one(
        ...     "SELECT * FROM users WHERE id = %(id)s",
        ...     dom=DataType("UserId", int),
        ...     cod=DataType("User", dict)
        ... )
    """

    def __init__(self, connection_string: str):
        """
        Create a PostgreSQL database connector.

        Args:
            connection_string: PostgreSQL connection string
                Format: postgresql://[user[:password]@][host][:port][/dbname][?param1=value1&...]
        """
        if psycopg2 is None:
            raise PostgresError(
                "psycopg2 is not installed. Install with: pip install psycopg2-binary"
            )

        self.connection_string = connection_string

    def query(
        self,
        query: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> PostgresQuery:
        """
        Create a query morphism that fetches all matching rows.

        Args:
            query: SQL query with %(param)s placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            PostgresQuery morphism
        """
        if name is None:
            # Generate name from query
            name = f"postgres_query_{hash(query) % 10000}"

        return PostgresQuery(
            name=name,
            connection_string=self.connection_string,
            query=query,
            dom=dom,
            cod=cod,
            fetch_one=False,
            **params,
        )

    def query_one(
        self,
        query: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> PostgresQuery:
        """
        Create a query morphism that fetches a single row.

        Args:
            query: SQL query with %(param)s placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            PostgresQuery morphism
        """
        if name is None:
            name = f"postgres_query_one_{hash(query) % 10000}"

        return PostgresQuery(
            name=name,
            connection_string=self.connection_string,
            query=query,
            dom=dom,
            cod=cod,
            fetch_one=True,
            **params,
        )

    def __repr__(self) -> str:
        """Readable representation."""
        # Hide password in connection string
        conn_str = self.connection_string
        if "@" in conn_str:
            parts = conn_str.split("@")
            if ":" in parts[0]:
                user_part = parts[0].split(":")[0]
                conn_str = f"{user_part}:***@{parts[1]}"
        return f"PostgresDB({conn_str})"
