"""
REST API connector.

Provides morphisms for RESTful API operations including:
- GET, POST, PUT, DELETE requests
- JSON request/response handling
- Authentication support
- Retry logic and error handling

Examples:
    >>> from quiver import DataType, execute
    >>> from quiver.connectors import RestAPI
    >>>
    >>> # Define types
    >>> UserId = DataType("UserId", int)
    >>> User = DataType("User", dict)
    >>>
    >>> # Create API connector
    >>> api = RestAPI(
    ...     base_url="https://api.example.com",
    ...     api_key=os.getenv("API_KEY")
    ... )
    >>>
    >>> # Create a GET request morphism
    >>> fetch_user = api.get(
    ...     "/users/{user_id}",
    ...     dom=UserId,
    ...     cod=User
    ... )
    >>>
    >>> # Execute
    >>> user = execute(fetch_user, 123)
    >>> print(user)  # {"id": 123, "name": "Alice", ...}
    >>>
    >>> # POST request
    >>> create_user = api.post(
    ...     "/users",
    ...     dom=User,
    ...     cod=User
    ... )
    >>> new_user = execute(create_user, {"name": "Bob", "email": "bob@example.com"})
"""

from typing import Any, Callable, Optional
from urllib.parse import urljoin

from ..core.types import DataType
from ..morphisms import APIMorphism, APIError


class RestGet(APIMorphism):
    """
    HTTP GET request morphism.

    Characteristics:
    - Effectful (network I/O)
    - Supports URL parameters and query strings
    - Returns JSON response
    - Automatic retry on failure

    Examples:
        >>> get_user = RestGet(
        ...     name="get_user",
        ...     base_url="https://api.example.com",
        ...     endpoint="/users/{user_id}",
        ...     dom=DataType("UserId", int),
        ...     cod=DataType("User", dict)
        ... )
        >>> user = execute(get_user, 123)
    """

    def __init__(
        self,
        name: str,
        base_url: str,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        api_key: Optional[str] = None,
        auth_header: str = "Authorization",
        query_params: Optional[Callable[[Any], dict]] = None,
        **params: Any,
    ):
        """
        Create a GET request morphism.

        Args:
            name: Operation name
            base_url: Base URL for the API
            endpoint: Endpoint path (supports {param} placeholders)
            dom: Domain (input type)
            cod: Codomain (output type)
            api_key: Optional API key for authentication
            auth_header: Header name for API key (default: "Authorization")
            query_params: Optional function to extract query params from input
            **params: Additional parameters
        """
        super().__init__(name, dom, cod, base_url, api_key, **params)
        self.endpoint = endpoint
        self.auth_header = auth_header
        self.query_params_fn = query_params

    def _build_request(self, data: Any) -> dict[str, Any]:
        """Build GET request from input data."""
        # Format endpoint with input data
        if isinstance(data, dict):
            url = urljoin(self.base_url, self.endpoint.format(**data))
            query_params = self.query_params_fn(data) if self.query_params_fn else {}
        else:
            # Single value - try to use it as path parameter
            url = urljoin(self.base_url, self.endpoint.replace("{}", str(data)))
            # Also try common parameter names
            url = url.replace("{id}", str(data))
            url = url.replace("{user_id}", str(data))
            url = url.replace("{value}", str(data))
            query_params = {}

        # Build headers
        headers = {}
        if self.api_key:
            if self.auth_header.lower() == "authorization":
                headers["Authorization"] = f"Bearer {self.api_key}"
            else:
                headers[self.auth_header] = self.api_key

        return {
            "method": "GET",
            "url": url,
            "params": query_params,
            "headers": headers,
        }

    def _parse_response(self, response: Any) -> Any:
        """Parse JSON response."""
        return response.json()


class RestPost(APIMorphism):
    """
    HTTP POST request morphism.

    Characteristics:
    - Effectful (network I/O, creates resources)
    - Sends JSON body
    - Returns JSON response
    - Automatic retry on failure

    Examples:
        >>> create_user = RestPost(
        ...     name="create_user",
        ...     base_url="https://api.example.com",
        ...     endpoint="/users",
        ...     dom=DataType("UserInput", dict),
        ...     cod=DataType("User", dict)
        ... )
        >>> user = execute(create_user, {"name": "Alice", "email": "alice@example.com"})
    """

    def __init__(
        self,
        name: str,
        base_url: str,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        api_key: Optional[str] = None,
        auth_header: str = "Authorization",
        **params: Any,
    ):
        """
        Create a POST request morphism.

        Args:
            name: Operation name
            base_url: Base URL for the API
            endpoint: Endpoint path
            dom: Domain (input type)
            cod: Codomain (output type)
            api_key: Optional API key for authentication
            auth_header: Header name for API key
            **params: Additional parameters
        """
        super().__init__(name, dom, cod, base_url, api_key, **params)
        self.endpoint = endpoint
        self.auth_header = auth_header

    def _build_request(self, data: Any) -> dict[str, Any]:
        """Build POST request from input data."""
        url = urljoin(self.base_url, self.endpoint)

        # Build headers
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            if self.auth_header.lower() == "authorization":
                headers["Authorization"] = f"Bearer {self.api_key}"
            else:
                headers[self.auth_header] = self.api_key

        return {
            "method": "POST",
            "url": url,
            "json": data,
            "headers": headers,
        }

    def _parse_response(self, response: Any) -> Any:
        """Parse JSON response."""
        return response.json()


class RestPut(APIMorphism):
    """
    HTTP PUT request morphism.

    Characteristics:
    - Effectful (network I/O, updates resources)
    - Sends JSON body
    - Returns JSON response
    - Automatic retry on failure

    Examples:
        >>> update_user = RestPut(
        ...     name="update_user",
        ...     base_url="https://api.example.com",
        ...     endpoint="/users/{id}",
        ...     dom=DataType("User", dict),
        ...     cod=DataType("User", dict)
        ... )
        >>> user = execute(update_user, {"id": 123, "name": "Alice Updated"})
    """

    def __init__(
        self,
        name: str,
        base_url: str,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        api_key: Optional[str] = None,
        auth_header: str = "Authorization",
        **params: Any,
    ):
        """Create a PUT request morphism."""
        super().__init__(name, dom, cod, base_url, api_key, **params)
        self.endpoint = endpoint
        self.auth_header = auth_header

    def _build_request(self, data: Any) -> dict[str, Any]:
        """Build PUT request from input data."""
        # Format endpoint with data
        if isinstance(data, dict):
            url = urljoin(self.base_url, self.endpoint.format(**data))
        else:
            url = urljoin(self.base_url, self.endpoint)

        # Build headers
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            if self.auth_header.lower() == "authorization":
                headers["Authorization"] = f"Bearer {self.api_key}"
            else:
                headers[self.auth_header] = self.api_key

        return {
            "method": "PUT",
            "url": url,
            "json": data,
            "headers": headers,
        }

    def _parse_response(self, response: Any) -> Any:
        """Parse JSON response."""
        return response.json()


class RestDelete(APIMorphism):
    """
    HTTP DELETE request morphism.

    Characteristics:
    - Effectful (network I/O, deletes resources)
    - Returns JSON response or None
    - Automatic retry on failure

    Examples:
        >>> delete_user = RestDelete(
        ...     name="delete_user",
        ...     base_url="https://api.example.com",
        ...     endpoint="/users/{user_id}",
        ...     dom=DataType("UserId", int),
        ...     cod=DataType("DeleteResult", dict)
        ... )
        >>> result = execute(delete_user, 123)
    """

    def __init__(
        self,
        name: str,
        base_url: str,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        api_key: Optional[str] = None,
        auth_header: str = "Authorization",
        **params: Any,
    ):
        """Create a DELETE request morphism."""
        super().__init__(name, dom, cod, base_url, api_key, **params)
        self.endpoint = endpoint
        self.auth_header = auth_header

    def _build_request(self, data: Any) -> dict[str, Any]:
        """Build DELETE request from input data."""
        # Format endpoint
        if isinstance(data, dict):
            url = urljoin(self.base_url, self.endpoint.format(**data))
        else:
            url = urljoin(self.base_url, self.endpoint.replace("{id}", str(data)))
            url = url.replace("{user_id}", str(data))

        # Build headers
        headers = {}
        if self.api_key:
            if self.auth_header.lower() == "authorization":
                headers["Authorization"] = f"Bearer {self.api_key}"
            else:
                headers[self.auth_header] = self.api_key

        return {
            "method": "DELETE",
            "url": url,
            "headers": headers,
        }

    def _parse_response(self, response: Any) -> Any:
        """Parse JSON response."""
        # DELETE might return empty response
        if response.status_code == 204:
            return None
        return response.json() if response.text else None


class RestAPI:
    """
    REST API connector factory.

    Provides a convenient interface for creating REST API morphisms.
    Manages base URL, authentication, and provides helper methods for
    common HTTP operations.

    Examples:
        >>> api = RestAPI(
        ...     base_url="https://api.example.com",
        ...     api_key=os.getenv("API_KEY")
        ... )
        >>>
        >>> # Create morphisms for different endpoints
        >>> get_user = api.get("/users/{id}", dom=UserId, cod=User)
        >>> create_user = api.post("/users", dom=UserInput, cod=User)
        >>> update_user = api.put("/users/{id}", dom=User, cod=User)
        >>> delete_user = api.delete("/users/{id}", dom=UserId, cod=DeleteResult)
        >>>
        >>> # Compose them
        >>> pipeline = create_user >> get_user >> update_user
    """

    def __init__(
        self,
        base_url: str,
        api_key: Optional[str] = None,
        auth_header: str = "Authorization",
    ):
        """
        Create a REST API connector.

        Args:
            base_url: Base URL for the API
            api_key: Optional API key for authentication
            auth_header: Header name for API key (default: "Authorization")
        """
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.auth_header = auth_header

    def get(
        self,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        query_params: Optional[Callable[[Any], dict]] = None,
        **params: Any,
    ) -> RestGet:
        """
        Create a GET request morphism.

        Args:
            endpoint: Endpoint path (supports {param} placeholders)
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            query_params: Optional function to extract query params
            **params: Additional parameters

        Returns:
            RestGet morphism
        """
        if name is None:
            name = f"GET {endpoint}"

        return RestGet(
            name=name,
            base_url=self.base_url,
            endpoint=endpoint,
            dom=dom,
            cod=cod,
            api_key=self.api_key,
            auth_header=self.auth_header,
            query_params=query_params,
            **params,
        )

    def post(
        self,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> RestPost:
        """
        Create a POST request morphism.

        Args:
            endpoint: Endpoint path
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            RestPost morphism
        """
        if name is None:
            name = f"POST {endpoint}"

        return RestPost(
            name=name,
            base_url=self.base_url,
            endpoint=endpoint,
            dom=dom,
            cod=cod,
            api_key=self.api_key,
            auth_header=self.auth_header,
            **params,
        )

    def put(
        self,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> RestPut:
        """
        Create a PUT request morphism.

        Args:
            endpoint: Endpoint path
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            RestPut morphism
        """
        if name is None:
            name = f"PUT {endpoint}"

        return RestPut(
            name=name,
            base_url=self.base_url,
            endpoint=endpoint,
            dom=dom,
            cod=cod,
            api_key=self.api_key,
            auth_header=self.auth_header,
            **params,
        )

    def delete(
        self,
        endpoint: str,
        dom: DataType,
        cod: DataType,
        name: Optional[str] = None,
        **params: Any,
    ) -> RestDelete:
        """
        Create a DELETE request morphism.

        Args:
            endpoint: Endpoint path
            dom: Domain (input type)
            cod: Codomain (output type)
            name: Optional operation name
            **params: Additional parameters

        Returns:
            RestDelete morphism
        """
        if name is None:
            name = f"DELETE {endpoint}"

        return RestDelete(
            name=name,
            base_url=self.base_url,
            endpoint=endpoint,
            dom=dom,
            cod=cod,
            api_key=self.api_key,
            auth_header=self.auth_header,
            **params,
        )

    def __repr__(self) -> str:
        """Readable representation."""
        auth = "authenticated" if self.api_key else "no auth"
        return f"RestAPI({self.base_url}, {auth})"
