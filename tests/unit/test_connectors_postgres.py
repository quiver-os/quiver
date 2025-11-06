"""
Tests for PostgreSQL connector.

Tests the PostgreSQL connector functionality including:
- Connection management
- Query execution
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
def mock_psycopg2():
    """Mock psycopg2 module."""
    with patch("quiver.connectors.postgres.psycopg2") as mock:
        # Create mock connection and cursor
        mock_conn = MagicMock()
        mock_cursor = MagicMock()

        # Setup mock behavior
        mock.connect.return_value = mock_conn
        mock_conn.cursor.return_value = mock_cursor
        mock_conn.closed = False

        # RealDictCursor mock
        mock.extras.RealDictCursor = Mock

        yield mock, mock_conn, mock_cursor


@pytest.fixture
def types():
    """Common types for testing."""
    UserId = DataType("UserId", int)
    User = DataType("User", dict)
    Users = DataType("Users", list)
    Params = DataType("Params", dict)
    return {"UserId": UserId, "User": User, "Users": Users, "Params": Params}


# =================================================================
# PostgresQuery Tests
# =================================================================


def test_postgres_query_basic(mock_psycopg2, types):
    """Test basic PostgreSQL query execution."""
    from quiver.connectors import PostgresQuery

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    Params = types["Params"]
    User = types["User"]

    # Setup mock cursor to return a user
    mock_cursor.fetchone.return_value = {"id": 123, "name": "Alice", "email": "alice@example.com"}

    # Create query morphism
    query = PostgresQuery(
        name="fetch_user",
        connection_string="postgresql://localhost/test",
        query="SELECT * FROM users WHERE id = %(user_id)s",
        dom=Params,
        cod=User,
        fetch_one=True,
    )

    # Execute
    result = execute(query, {"user_id": 123})

    # Verify
    assert result["id"] == 123
    assert result["name"] == "Alice"
    assert result["email"] == "alice@example.com"

    # Verify cursor was called correctly
    mock_cursor.execute.assert_called_once()
    mock_cursor.fetchone.assert_called_once()


def test_postgres_query_fetch_all(mock_psycopg2, types):
    """Test PostgreSQL query that fetches multiple rows."""
    from quiver.connectors import PostgresQuery

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    Params = types["Params"]
    Users = types["Users"]

    # Setup mock cursor to return multiple users
    mock_cursor.fetchall.return_value = [
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"},
        {"id": 3, "name": "Charlie"},
    ]

    # Create query morphism
    query = PostgresQuery(
        name="fetch_users",
        connection_string="postgresql://localhost/test",
        query="SELECT * FROM users",
        dom=Params,
        cod=Users,
        fetch_one=False,
    )

    # Execute
    result = execute(query, {})

    # Verify
    assert len(result) == 3
    assert result[0]["name"] == "Alice"
    assert result[1]["name"] == "Bob"
    assert result[2]["name"] == "Charlie"

    # Verify cursor was called correctly
    mock_cursor.execute.assert_called_once()
    mock_cursor.fetchall.assert_called_once()


def test_postgres_query_error_handling(mock_psycopg2, types):
    """Test error handling in PostgreSQL queries."""
    from quiver.connectors import PostgresQuery, PostgresError

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    Params = types["Params"]
    User = types["User"]

    # Create actual exception class
    class MockPsycopg2Error(Exception):
        pass

    # Setup mock error
    mock_pg.Error = MockPsycopg2Error
    mock_cursor.execute.side_effect = MockPsycopg2Error("Database error")

    # Create query morphism
    query = PostgresQuery(
        name="fetch_user",
        connection_string="postgresql://localhost/test",
        query="SELECT * FROM users WHERE id = %(user_id)s",
        dom=Params,
        cod=User,
        fetch_one=True,
    )

    # Execute should raise PostgresError
    with pytest.raises(PostgresError, match="PostgreSQL query failed"):
        execute(query, {"user_id": 123})


# =================================================================
# PostgresDB Factory Tests
# =================================================================


def test_postgres_db_factory(mock_psycopg2, types):
    """Test PostgresDB factory methods."""
    from quiver.connectors import PostgresDB

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    UserId = types["UserId"]
    User = types["User"]

    # Create database connector
    db = PostgresDB("postgresql://localhost/test")

    # Create query using factory
    query = db.query(
        "SELECT * FROM users WHERE id = %(id)s",
        dom=UserId,
        cod=User,
    )

    # Verify query was created correctly
    assert query.connection_string == "postgresql://localhost/test"
    assert query.fetch_one is False


def test_postgres_db_query_one(mock_psycopg2, types):
    """Test PostgresDB query_one method."""
    from quiver.connectors import PostgresDB

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    UserId = types["UserId"]
    User = types["User"]

    # Create database connector
    db = PostgresDB("postgresql://localhost/test")

    # Create single-row query
    query = db.query_one(
        "SELECT * FROM users WHERE id = %(id)s",
        dom=UserId,
        cod=User,
    )

    # Verify fetch_one is True
    assert query.fetch_one is True


def test_postgres_db_repr(mock_psycopg2):
    """Test PostgresDB __repr__ hides password."""
    from quiver.connectors import PostgresDB

    mock_pg, mock_conn, mock_cursor = mock_psycopg2

    # Create DB with password in connection string
    db = PostgresDB("postgresql://user:password@localhost/test")

    # Verify password is hidden
    repr_str = repr(db)
    assert "password" not in repr_str
    assert "***" in repr_str


# =================================================================
# Integration-style Tests
# =================================================================


def test_postgres_composition(mock_psycopg2, types):
    """Test composing PostgreSQL morphisms with other morphisms."""
    from quiver.connectors import PostgresQuery
    from quiver.morphisms import Transform

    mock_pg, mock_conn, mock_cursor = mock_psycopg2
    Params = types["Params"]
    User = types["User"]

    # Setup mock cursor
    mock_cursor.fetchone.return_value = {"id": 123, "name": "alice"}

    # Create query morphism
    fetch_user = PostgresQuery(
        name="fetch_user",
        connection_string="postgresql://localhost/test",
        query="SELECT * FROM users WHERE id = %(user_id)s",
        dom=Params,
        cod=User,
        fetch_one=True,
    )

    # Create transform to uppercase name
    class UppercaseName(Transform):
        def __init__(self):
            super().__init__(name="uppercase", dom=User, cod=User)

        def execute_impl(self, data):
            data["name"] = data["name"].upper()
            return data

    uppercase = UppercaseName()

    # Compose
    pipeline = fetch_user >> uppercase

    # Execute
    result = execute(pipeline, {"user_id": 123})

    # Verify
    assert result["name"] == "ALICE"


def test_postgres_missing_dependency():
    """Test error when psycopg2 is not installed."""
    # This test checks the import guard
    with patch("quiver.connectors.postgres.psycopg2", None):
        from quiver.connectors.postgres import PostgresError, PostgresDB

        with pytest.raises(PostgresError, match="psycopg2 is not installed"):
            PostgresDB("postgresql://localhost/test")
