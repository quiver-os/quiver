"""
Neo4j graph database connector.

Provides morphisms for Neo4j database operations including:
- Cypher query execution
- Parameter binding
- Node and relationship queries
- Transaction support
- Connection management

Examples:
    >>> from quiver import DataType, execute
    >>> from quiver.connectors import Neo4jDB
    >>>
    >>> # Define types
    >>> BillId = DataType("BillId", str)
    >>> Bill = DataType("Bill", dict)
    >>>
    >>> # Create database connection
    >>> db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))
    >>>
    >>> # Create a query morphism
    >>> fetch_bill = db.query(
    ...     "MATCH (b:Bill {id: $bill_id}) RETURN b",
    ...     dom=BillId,
    ...     cod=Bill
    ... )
    >>>
    >>> # Execute
    >>> bill = execute(fetch_bill, "HB-1234")
    >>> print(bill)  # {"id": "HB-1234", "title": "...", ...}
    >>>
    >>> # Compose with other morphisms
    >>> fetch_sponsors = db.query(
    ...     '''
    ...     MATCH (b:Bill {id: $bill_id})<-[:SPONSORS]-(l:Legislator)
    ...     RETURN l
    ...     ''',
    ...     dom=BillId,
    ...     cod=DataType("Sponsors", list)
    ... )
    >>> pipeline = fetch_bill >> transform_bill >> fetch_sponsors
"""

from typing import Any, Optional, Tuple

try:
    from neo4j import GraphDatabase, Driver, Session
    from neo4j.exceptions import Neo4jError as _Neo4jDriverError
except ImportError:
    GraphDatabase = None  # type: ignore
    Driver = None  # type: ignore
    Session = None  # type: ignore
    _Neo4jDriverError = Exception  # type: ignore

from ..core.types import DataType
from ..morphisms import DatabaseQuery


class Neo4jError(Exception):
    """Exception raised when Neo4j operations fail."""

    pass


class Neo4jQuery(DatabaseQuery):
    """
    A single Neo4j Cypher query morphism.

    This is a concrete morphism that executes a Cypher query against Neo4j.
    It supports parameter binding and returns results as dictionaries.

    Characteristics:
    - Effectful (reads from/writes to graph database)
    - Supports parameter binding ($param syntax)
    - Returns records as dictionaries
    - Automatically handles connection management
    - Tracks NETWORK | DATABASE | TIME effects

    Examples:
        >>> query = Neo4jQuery(
        ...     name="fetch_bill",
        ...     uri="bolt://localhost:7687",
        ...     auth=("neo4j", "password"),
        ...     query="MATCH (b:Bill {id: $bill_id}) RETURN b",
        ...     dom=DataType("BillId", str),
        ...     cod=DataType("Bill", dict)
        ... )
        >>> result = execute(query, "HB-1234")
    """

    def __init__(
        self,
        name: str,
        uri: str,
        auth: Optional[Tuple[str, str]],
        query: str,
        dom: DataType,
        cod: DataType,
        fetch_one: bool = False,
        database: str = "neo4j",
        **params: Any,
    ):
        """
        Create a Neo4j query morphism.

        Args:
            name: Operation name
            uri: Neo4j connection URI (e.g., "bolt://localhost:7687")
            auth: Tuple of (username, password) for authentication
            query: Cypher query with $param placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            fetch_one: If True, fetch only one record. If False, fetch all records.
            database: Neo4j database name (default: "neo4j")
            **params: Additional parameters
        """
        if GraphDatabase is None:
            raise Neo4jError(
                "neo4j is not installed. Install with: pip install neo4j"
            )

        super().__init__(name, dom, cod, query=query, **params)
        self.uri = uri
        self.auth = auth
        self.fetch_one = fetch_one
        self.database = database
        self._driver: Optional[Driver] = None

    def _get_driver(self) -> Driver:
        """Get or create a Neo4j driver."""
        if self._driver is None:
            self._driver = GraphDatabase.driver(self.uri, auth=self.auth)
        return self._driver

    def execute_impl(self, data: Any) -> Any:
        """
        Execute the Cypher query.

        Args:
            data: Input data to bind to query parameters.
                  Can be a dict (for named params) or a single value.

        Returns:
            Query results as dict(s):
            - If fetch_one=True: single dict or None
            - If fetch_one=False: list of dicts

        Raises:
            Neo4jError: If query execution fails
        """
        driver = self._get_driver()

        try:
            with driver.session(database=self.database) as session:
                # Prepare parameters
                if isinstance(data, dict):
                    params = data
                else:
                    # If data is not a dict, wrap it with a default key
                    # This allows simple queries like MATCH (n {id: $value})
                    params = {"value": data}

                # Execute query
                result = session.run(self.query, params)

                # Fetch results
                if self.fetch_one:
                    record = result.single()
                    if record is None:
                        return None
                    # Convert Record to dict
                    # Records can have multiple fields, so we return all of them
                    return dict(record)
                else:
                    records = result.data()  # Returns list of dicts
                    return records

        except _Neo4jDriverError as e:
            raise Neo4jError(f"Neo4j query failed: {e}") from e
        except Exception as e:
            raise Neo4jError(f"Neo4j query failed: {e}") from e

    def close(self) -> None:
        """Close the database connection."""
        if self._driver:
            self._driver.close()
            self._driver = None

    def __del__(self) -> None:
        """Cleanup connection on deletion."""
        try:
            self.close()
        except Exception:
            pass  # Ignore errors during cleanup


class Neo4jDB:
    """
    Neo4j graph database connection factory.

    Provides a convenient interface for creating Neo4j query morphisms.
    Manages connection URIs and provides helper methods.

    Examples:
        >>> db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))
        >>>
        >>> # Create query morphisms
        >>> fetch_bill = db.query(
        ...     "MATCH (b:Bill {id: $id}) RETURN b",
        ...     dom=DataType("BillId", str),
        ...     cod=DataType("Bill", dict)
        ... )
        >>>
        >>> # Or use shorthand for single-record queries
        >>> get_bill = db.query_one(
        ...     "MATCH (b:Bill {id: $id}) RETURN b",
        ...     dom=DataType("BillId", str),
        ...     cod=DataType("Bill", dict)
        ... )
        >>>
        >>> # Find relationships
        >>> find_sponsors = db.query(
        ...     '''
        ...     MATCH (b:Bill {id: $bill_id})<-[:SPONSORS]-(l:Legislator)
        ...     RETURN l.name as name, l.party as party
        ...     ''',
        ...     dom=DataType("BillId", str),
        ...     cod=DataType("Sponsors", list)
        ... )
    """

    def __init__(
        self,
        uri: str,
        auth: Optional[Tuple[str, str]] = None,
        database: str = "neo4j",
    ):
        """
        Create a Neo4j database connector.

        Args:
            uri: Neo4j connection URI
                Format: bolt://[host][:port]
                        or neo4j://[host][:port]
                        or neo4j+s://[host][:port]
            auth: Tuple of (username, password), or None for no auth
            database: Database name (default: "neo4j")
        """
        if GraphDatabase is None:
            raise Neo4jError(
                "neo4j is not installed. Install with: pip install neo4j"
            )

        self.uri = uri
        self.auth = auth
        self.database = database

    def query(
        self,
        query: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> Neo4jQuery:
        """
        Create a query morphism that fetches all matching records.

        Args:
            query: Cypher query with $param placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            Neo4jQuery morphism
        """
        if name is None:
            # Generate name from query
            name = f"neo4j_query_{hash(query) % 10000}"

        return Neo4jQuery(
            name=name,
            uri=self.uri,
            auth=self.auth,
            query=query,
            dom=dom,
            cod=cod,
            fetch_one=False,
            database=self.database,
            **params,
        )

    def query_one(
        self,
        query: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> Neo4jQuery:
        """
        Create a query morphism that fetches a single record.

        Args:
            query: Cypher query with $param placeholders
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            Neo4jQuery morphism
        """
        if name is None:
            name = f"neo4j_query_one_{hash(query) % 10000}"

        return Neo4jQuery(
            name=name,
            uri=self.uri,
            auth=self.auth,
            query=query,
            dom=dom,
            cod=cod,
            fetch_one=True,
            database=self.database,
            **params,
        )

    def __repr__(self) -> str:
        """Readable representation."""
        # Hide password in connection string
        auth_str = "***" if self.auth else "no auth"
        return f"Neo4jDB({self.uri}, auth={auth_str}, database={self.database})"
