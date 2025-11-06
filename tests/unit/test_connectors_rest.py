"""
Tests for REST API connector.

Tests the REST API connector functionality including:
- GET, POST, PUT, DELETE requests
- JSON handling
- Authentication
- Error handling
"""

import pytest
from unittest.mock import Mock, patch, MagicMock

from quiver.core import DataType, execute


# =================================================================
# Test Fixtures
# =================================================================


@pytest.fixture
def types():
    """Common types for testing."""
    UserId = DataType("UserId", int)
    User = DataType("User", dict)
    Users = DataType("Users", list)
    Params = DataType("Params", dict)
    return {"UserId": UserId, "User": User, "Users": Users, "Params": Params}


@pytest.fixture
def mock_requests():
    """Mock requests library."""
    with patch("quiver.morphisms.api.requests") as mock:
        # Create mock response
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": 123, "name": "Alice"}

        # Create mock session
        mock_session = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session.post.return_value = mock_response
        mock_session.put.return_value = mock_response
        mock_session.delete.return_value = mock_response

        # Mock Session class
        mock.Session.return_value = mock_session

        yield mock, mock_session, mock_response


# =================================================================
# RestGet Tests
# =================================================================


def test_rest_get_basic(mock_requests, types):
    """Test basic GET request."""
    from quiver.connectors import RestGet

    mock_req, mock_session, mock_response = mock_requests
    Params = types["Params"]
    User = types["User"]

    # Create GET morphism
    get_user = RestGet(
        name="get_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=Params,
        cod=User,
    )

    # Execute
    result = execute(get_user, {"user_id": 123})

    # Verify
    assert result["id"] == 123
    assert result["name"] == "Alice"

    # Verify request was made correctly
    mock_session.get.assert_called_once()
    call_args = mock_session.get.call_args
    assert "/users" in call_args[0][0]


def test_rest_get_with_auth(mock_requests, types):
    """Test GET request with authentication."""
    from quiver.connectors import RestGet

    mock_req, mock_session, mock_response = mock_requests
    Params = types["Params"]
    User = types["User"]

    # Create GET morphism with API key
    get_user = RestGet(
        name="get_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=Params,
        cod=User,
        api_key="test-key-123",
    )

    # Execute
    result = execute(get_user, {"user_id": 123})

    # Verify auth header was sent
    call_args = mock_session.get.call_args
    headers = call_args[1]["headers"]
    assert "Authorization" in headers
    assert "Bearer test-key-123" in headers["Authorization"]


# =================================================================
# RestPost Tests
# =================================================================


def test_rest_post_basic(mock_requests, types):
    """Test basic POST request."""
    from quiver.connectors import RestPost

    mock_req, mock_session, mock_response = mock_requests
    User = types["User"]

    # Setup mock to return created user
    mock_response.json.return_value = {"id": 456, "name": "Bob", "email": "bob@example.com"}

    # Create POST morphism
    create_user = RestPost(
        name="create_user",
        base_url="https://api.example.com",
        endpoint="/users",
        dom=User,
        cod=User,
    )

    # Execute
    result = execute(create_user, {"name": "Bob", "email": "bob@example.com"})

    # Verify
    assert result["id"] == 456
    assert result["name"] == "Bob"

    # Verify request was made correctly
    mock_session.post.assert_called_once()
    call_args = mock_session.post.call_args
    assert call_args[1]["json"]["name"] == "Bob"


def test_rest_post_with_auth(mock_requests, types):
    """Test POST request with authentication."""
    from quiver.connectors import RestPost

    mock_req, mock_session, mock_response = mock_requests
    User = types["User"]

    # Create POST morphism with API key
    create_user = RestPost(
        name="create_user",
        base_url="https://api.example.com",
        endpoint="/users",
        dom=User,
        cod=User,
        api_key="test-key-123",
    )

    # Execute
    result = execute(create_user, {"name": "Bob"})

    # Verify auth header was sent
    call_args = mock_session.post.call_args
    headers = call_args[1]["headers"]
    assert "Authorization" in headers


# =================================================================
# RestPut Tests
# =================================================================


def test_rest_put_basic(mock_requests, types):
    """Test basic PUT request."""
    from quiver.connectors import RestPut

    mock_req, mock_session, mock_response = mock_requests
    User = types["User"]

    # Setup mock to return updated user
    mock_response.json.return_value = {"id": 123, "name": "Alice Updated"}

    # Create PUT morphism
    update_user = RestPut(
        name="update_user",
        base_url="https://api.example.com",
        endpoint="/users/{id}",
        dom=User,
        cod=User,
    )

    # Execute
    result = execute(update_user, {"id": 123, "name": "Alice Updated"})

    # Verify
    assert result["name"] == "Alice Updated"

    # Verify request was made correctly
    mock_session.put.assert_called_once()


# =================================================================
# RestDelete Tests
# =================================================================


def test_rest_delete_basic(mock_requests, types):
    """Test basic DELETE request."""
    from quiver.connectors import RestDelete

    mock_req, mock_session, mock_response = mock_requests
    UserId = types["UserId"]
    User = types["User"]

    # Setup mock to return success response
    mock_response.json.return_value = {"success": True}

    # Create DELETE morphism
    delete_user = RestDelete(
        name="delete_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=UserId,
        cod=User,
    )

    # Execute
    result = execute(delete_user, 123)

    # Verify
    assert result["success"] is True

    # Verify request was made correctly
    mock_session.delete.assert_called_once()


def test_rest_delete_no_content(mock_requests, types):
    """Test DELETE request with 204 No Content response."""
    from quiver.connectors import RestDelete

    mock_req, mock_session, mock_response = mock_requests
    UserId = types["UserId"]
    User = types["User"]

    # Setup mock to return 204 No Content
    mock_response.status_code = 204
    mock_response.text = ""

    # Create DELETE morphism
    delete_user = RestDelete(
        name="delete_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=UserId,
        cod=User,
    )

    # Execute
    result = execute(delete_user, 123)

    # Verify - should return None for 204
    assert result is None


# =================================================================
# RestAPI Factory Tests
# =================================================================


def test_rest_api_factory(mock_requests, types):
    """Test RestAPI factory methods."""
    from quiver.connectors import RestAPI

    mock_req, mock_session, mock_response = mock_requests
    UserId = types["UserId"]
    User = types["User"]

    # Create API connector
    api = RestAPI(base_url="https://api.example.com", api_key="test-key")

    # Create morphisms using factory
    get_user = api.get("/users/{id}", dom=UserId, cod=User)
    create_user = api.post("/users", dom=User, cod=User)
    update_user = api.put("/users/{id}", dom=User, cod=User)
    delete_user = api.delete("/users/{id}", dom=UserId, cod=User)

    # Verify morphisms were created correctly
    assert get_user.base_url == "https://api.example.com"
    assert create_user.api_key == "test-key"
    assert update_user.endpoint == "/users/{id}"


def test_rest_api_repr(mock_requests):
    """Test RestAPI __repr__."""
    from quiver.connectors import RestAPI

    mock_req, mock_session, mock_response = mock_requests

    # Without auth
    api1 = RestAPI("https://api.example.com")
    assert "no auth" in repr(api1)

    # With auth
    api2 = RestAPI("https://api.example.com", api_key="test-key")
    assert "authenticated" in repr(api2)


# =================================================================
# Integration Tests
# =================================================================


def test_rest_composition(mock_requests, types):
    """Test composing REST morphisms with other morphisms."""
    from quiver.connectors import RestGet
    from quiver.morphisms import Transform

    mock_req, mock_session, mock_response = mock_requests
    Params = types["Params"]
    User = types["User"]

    # Setup mock
    mock_response.json.return_value = {"id": 123, "name": "alice"}

    # Create GET morphism
    fetch_user = RestGet(
        name="fetch_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=Params,
        cod=User,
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


def test_rest_error_handling(mock_requests, types):
    """Test error handling in REST requests."""
    from quiver.connectors import RestGet
    from quiver.morphisms import APIError

    mock_req, mock_session, mock_response = mock_requests
    Params = types["Params"]
    User = types["User"]

    # Create actual exception class
    class MockRequestException(Exception):
        pass

    # Setup mock error
    mock_req.exceptions.RequestException = MockRequestException
    mock_session.get.side_effect = MockRequestException("Network error")

    # Create GET morphism
    get_user = RestGet(
        name="get_user",
        base_url="https://api.example.com",
        endpoint="/users/{user_id}",
        dom=Params,
        cod=User,
    )

    # Execute should raise APIError
    with pytest.raises(APIError, match="API request failed"):
        execute(get_user, {"user_id": 123})
