"""
Tests for Neo4j connector.

Tests the Neo4j connector functionality including:
- Connection management
- Cypher query execution
- Parameter binding
- Error handling
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from quiver.core import DataType, execute


# =================================================================
# Test Fixtures
# =================================================================


@pytest.fixture
def mock_neo4j():
    """Mock neo4j module."""
    with patch("quiver.connectors.neo4j.GraphDatabase") as mock_gd:
        # Create mock driver and session
        mock_driver = MagicMock()
        mock_session = MagicMock()
        mock_result = MagicMock()

        # Setup mock behavior
        mock_gd.driver.return_value = mock_driver
        mock_driver.session.return_value.__enter__.return_value = mock_session
        mock_driver.session.return_value.__exit__.return_value = None
        mock_session.run.return_value = mock_result

        # Create a mock Neo4jError
        class MockNeo4jError(Exception):
            pass

        yield mock_gd, mock_driver, mock_session, mock_result, MockNeo4jError


@pytest.fixture
def types():
    """Common types for testing."""
    BillId = DataType("BillId", str)
    Bill = DataType("Bill", dict)
    Bills = DataType("Bills", list)
    Params = DataType("Params", dict)  # For dict-based parameters
    return {"BillId": BillId, "Bill": Bill, "Bills": Bills, "Params": Params}


# =================================================================
# Neo4jQuery Tests
# =================================================================


def test_neo4j_query_basic(mock_neo4j, types):
    """Test basic Neo4j query execution."""
    from quiver.connectors import Neo4jQuery

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    Params = types["Params"]
    Bill = types["Bill"]

    # Setup mock result to return a bill
    mock_result.single.return_value = {
        "b": {"id": "HB-1234", "title": "Test Bill", "status": "active"}
    }

    # Create query morphism
    query = Neo4jQuery(
        name="fetch_bill",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="MATCH (b:Bill {id: $bill_id}) RETURN b",
        dom=Params,
        cod=Bill,
        fetch_one=True,
    )

    # Execute
    result = execute(query, {"bill_id": "HB-1234"})

    # Verify
    assert "b" in result
    assert result["b"]["id"] == "HB-1234"
    assert result["b"]["title"] == "Test Bill"

    # Verify session was called correctly
    mock_session.run.assert_called_once()
    mock_result.single.assert_called_once()


def test_neo4j_query_fetch_all(mock_neo4j, types):
    """Test Neo4j query that fetches multiple records."""
    from quiver.connectors import Neo4jQuery

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    Params = types["Params"]
    Bills = types["Bills"]

    # Setup mock result to return multiple bills
    mock_result.data.return_value = [
        {"b": {"id": "HB-1", "title": "Bill 1"}},
        {"b": {"id": "HB-2", "title": "Bill 2"}},
        {"b": {"id": "HB-3", "title": "Bill 3"}},
    ]

    # Create query morphism
    query = Neo4jQuery(
        name="fetch_bills",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="MATCH (b:Bill) RETURN b",
        dom=Params,
        cod=Bills,
        fetch_one=False,
    )

    # Execute
    result = execute(query, {})

    # Verify
    assert len(result) == 3
    assert result[0]["b"]["id"] == "HB-1"
    assert result[1]["b"]["id"] == "HB-2"
    assert result[2]["b"]["id"] == "HB-3"

    # Verify session was called correctly
    mock_session.run.assert_called_once()
    mock_result.data.assert_called_once()


def test_neo4j_query_with_simple_value(mock_neo4j, types):
    """Test Neo4j query with simple (non-dict) input value."""
    from quiver.connectors import Neo4jQuery

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    BillId = types["BillId"]
    Bill = types["Bill"]

    # Setup mock result
    mock_result.single.return_value = {"b": {"id": "HB-1234"}}

    # Create query morphism
    query = Neo4jQuery(
        name="fetch_bill",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="MATCH (b:Bill {id: $value}) RETURN b",
        dom=BillId,
        cod=Bill,
        fetch_one=True,
    )

    # Execute with simple string (not dict)
    result = execute(query, "HB-1234")

    # Verify - data should be wrapped in {"value": ...}
    call_args = mock_session.run.call_args
    assert call_args[0][1] == {"value": "HB-1234"}


def test_neo4j_query_error_handling(mock_neo4j, types):
    """Test error handling in Neo4j queries."""
    from quiver.connectors import Neo4jQuery, Neo4jError

    mock_gd, mock_driver, mock_session, mock_result, MockNeo4jError = mock_neo4j
    Params = types["Params"]
    Bill = types["Bill"]

    # Patch the _Neo4jDriverError in the neo4j module
    with patch("quiver.connectors.neo4j._Neo4jDriverError", MockNeo4jError):
        # Setup mock error
        mock_session.run.side_effect = MockNeo4jError("Database error")

        # Create query morphism
        query = Neo4jQuery(
            name="fetch_bill",
            uri="bolt://localhost:7687",
            auth=("neo4j", "password"),
            query="MATCH (b:Bill {id: $bill_id}) RETURN b",
            dom=Params,
            cod=Bill,
            fetch_one=True,
        )

        # Execute should raise Neo4jError
        with pytest.raises(Neo4jError, match="Neo4j query failed"):
            execute(query, {"bill_id": "HB-1234"})


def test_neo4j_query_returns_none_for_no_results(mock_neo4j, types):
    """Test Neo4j query returns None when no results found with fetch_one."""
    from quiver.connectors import Neo4jQuery

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    Params = types["Params"]
    Bill = types["Bill"]

    # Setup mock result to return None
    mock_result.single.return_value = None

    # Create query morphism
    query = Neo4jQuery(
        name="fetch_bill",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="MATCH (b:Bill {id: $bill_id}) RETURN b",
        dom=Params,
        cod=Bill,
        fetch_one=True,
    )

    # Execute
    result = execute(query, {"bill_id": "NONEXISTENT"})

    # Verify None returned
    assert result is None


# =================================================================
# Neo4jDB Factory Tests
# =================================================================


def test_neo4j_db_factory(mock_neo4j, types):
    """Test Neo4jDB factory methods."""
    from quiver.connectors import Neo4jDB

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    BillId = types["BillId"]
    Bill = types["Bill"]

    # Create database connector
    db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))

    # Create query using factory
    query = db.query(
        "MATCH (b:Bill {id: $id}) RETURN b",
        dom=BillId,
        cod=Bill,
    )

    # Verify query was created correctly
    assert query.uri == "bolt://localhost:7687"
    assert query.fetch_one is False
    assert query.database == "neo4j"


def test_neo4j_db_query_one(mock_neo4j, types):
    """Test Neo4jDB query_one method."""
    from quiver.connectors import Neo4jDB

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    BillId = types["BillId"]
    Bill = types["Bill"]

    # Create database connector
    db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))

    # Create single-record query
    query = db.query_one(
        "MATCH (b:Bill {id: $id}) RETURN b",
        dom=BillId,
        cod=Bill,
    )

    # Verify fetch_one is True
    assert query.fetch_one is True


def test_neo4j_db_custom_database(mock_neo4j, types):
    """Test Neo4jDB with custom database name."""
    from quiver.connectors import Neo4jDB

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    BillId = types["BillId"]
    Bill = types["Bill"]

    # Create database connector with custom database
    db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"), database="bills")

    # Create query
    query = db.query(
        "MATCH (b:Bill) RETURN b",
        dom=BillId,
        cod=Bill,
    )

    # Verify database name
    assert query.database == "bills"


def test_neo4j_db_repr(mock_neo4j):
    """Test Neo4jDB __repr__ hides password."""
    from quiver.connectors import Neo4jDB

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j

    # Create DB with authentication
    db = Neo4jDB("bolt://localhost:7687", auth=("neo4j", "password"))

    # Verify password is hidden
    repr_str = repr(db)
    assert "password" not in repr_str
    assert "***" in repr_str


def test_neo4j_db_no_auth(mock_neo4j):
    """Test Neo4jDB without authentication."""
    from quiver.connectors import Neo4jDB

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j

    # Create DB without auth
    db = Neo4jDB("bolt://localhost:7687")

    # Verify repr shows no auth
    repr_str = repr(db)
    assert "no auth" in repr_str


# =================================================================
# Integration-style Tests
# =================================================================


def test_neo4j_composition(mock_neo4j, types):
    """Test composing Neo4j morphisms with other morphisms."""
    from quiver.connectors import Neo4jQuery
    from quiver.morphisms import Transform

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    Params = types["Params"]
    Bill = types["Bill"]

    # Setup mock result
    mock_result.single.return_value = {"b": {"id": "HB-1234", "title": "test bill"}}

    # Create query morphism
    fetch_bill = Neo4jQuery(
        name="fetch_bill",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="MATCH (b:Bill {id: $bill_id}) RETURN b",
        dom=Params,
        cod=Bill,
        fetch_one=True,
    )

    # Create transform to uppercase title
    class UppercaseTitle(Transform):
        def __init__(self):
            super().__init__(name="uppercase", dom=Bill, cod=Bill)

        def execute_impl(self, data):
            data["b"]["title"] = data["b"]["title"].upper()
            return data

    uppercase = UppercaseTitle()

    # Compose
    pipeline = fetch_bill >> uppercase

    # Execute
    result = execute(pipeline, {"bill_id": "HB-1234"})

    # Verify
    assert result["b"]["title"] == "TEST BILL"


def test_neo4j_missing_dependency():
    """Test error when neo4j is not installed."""
    # This test checks the import guard
    with patch("quiver.connectors.neo4j.GraphDatabase", None):
        from quiver.connectors.neo4j import Neo4jError, Neo4jDB

        with pytest.raises(Neo4jError, match="neo4j is not installed"):
            Neo4jDB("bolt://localhost:7687")


def test_neo4j_relationship_query(mock_neo4j, types):
    """Test querying relationships in Neo4j."""
    from quiver.connectors import Neo4jQuery

    mock_gd, mock_driver, mock_session, mock_result, _ = mock_neo4j
    Params = types["Params"]
    Sponsors = DataType("Sponsors", list)

    # Setup mock result for relationship query
    mock_result.data.return_value = [
        {"name": "Alice", "party": "D"},
        {"name": "Bob", "party": "R"},
    ]

    # Create query morphism
    query = Neo4jQuery(
        name="fetch_sponsors",
        uri="bolt://localhost:7687",
        auth=("neo4j", "password"),
        query="""
            MATCH (b:Bill {id: $bill_id})<-[:SPONSORS]-(l:Legislator)
            RETURN l.name as name, l.party as party
        """,
        dom=Params,
        cod=Sponsors,
        fetch_one=False,
    )

    # Execute
    result = execute(query, {"bill_id": "HB-1234"})

    # Verify
    assert len(result) == 2
    assert result[0]["name"] == "Alice"
    assert result[1]["name"] == "Bob"
