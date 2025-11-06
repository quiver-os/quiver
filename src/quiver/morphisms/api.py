"""Base classes for API integrations."""

from abc import abstractmethod
from typing import Any, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from ..core.types import DataType
from .types import APICall


class APIError(Exception):
    """Exception raised when API operations fail."""

    pass


class APIMorphism(APICall):
    """
    Base class for API-based morphisms.

    Provides common functionality for HTTP APIs:
    - Request retry logic
    - Error handling
    - Rate limiting support
    - Authentication
    - Session management

    Examples:
        >>> class FetchBills(APIMorphism):
        ...     def __init__(self):
        ...         super().__init__(
        ...             "FetchBills",
        ...             Query_T,
        ...             Bills_T,
        ...             base_url="https://api.example.com",
        ...             api_key=os.getenv("API_KEY")
        ...         )
        ...
        ...     def _build_request(self, data):
        ...         return {
        ...             "url": f"{self.base_url}/bills",
        ...             "params": {"state": data["state"]}
        ...         }
        ...
        ...     def _parse_response(self, response):
        ...         return response.json()
    """

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        base_url: str,
        api_key: Optional[str] = None,
        timeout: int = 30,
        max_retries: int = 3,
        **params: Any,
    ):
        """
        Create an API morphism.

        Args:
            name: Operation name
            dom: Domain (input type)
            cod: Codomain (output type)
            base_url: Base URL for the API
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            **params: Additional parameters
        """
        super().__init__(name, dom, cod, endpoint=base_url, **params)
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

        # Create session with retry logic
        self.session = requests.Session()
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PUT", "DELETE"],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)

    @abstractmethod
    def _build_request(self, data: Any) -> dict[str, Any]:
        """
        Build API request from input data.

        Args:
            data: Input data

        Returns:
            Dictionary with request configuration:
            - url: Request URL (optional, defaults to base_url)
            - params: Query parameters
            - headers: Request headers
            - json: JSON body (for POST)

        Examples:
            >>> def _build_request(self, data):
            ...     return {
            ...         "url": f"{self.base_url}/search",
            ...         "params": {"q": data["query"]},
            ...         "headers": {"Authorization": f"Bearer {self.api_key}"}
            ...     }
        """
        pass

    @abstractmethod
    def _parse_response(self, response: requests.Response) -> Any:
        """
        Parse API response into target schema format.

        Args:
            response: HTTP response object

        Returns:
            Parsed data matching codomain type

        Examples:
            >>> def _parse_response(self, response):
            ...     data = response.json()
            ...     return {"bills": data["results"]}
        """
        pass

    def execute_impl(self, data: Any) -> Any:
        """
        Execute API call.

        This is the implementation required by Morphism.
        It builds the request, makes the call, and parses the response.

        Args:
            data: Input data

        Returns:
            Parsed response data

        Raises:
            APIError: If the request fails or response cannot be parsed
        """
        # Build request
        request_config = self._build_request(data)

        # Make request
        try:
            method = request_config.get("method", "GET").upper()
            url = request_config.get("url", self.base_url)
            params = request_config.get("params", {})
            headers = request_config.get("headers", {})
            json_data = request_config.get("json")

            if method == "GET":
                response = self.session.get(
                    url, params=params, headers=headers, timeout=self.timeout
                )
            elif method == "POST":
                response = self.session.post(
                    url,
                    params=params,
                    headers=headers,
                    json=json_data,
                    timeout=self.timeout,
                )
            elif method == "PUT":
                response = self.session.put(
                    url,
                    params=params,
                    headers=headers,
                    json=json_data,
                    timeout=self.timeout,
                )
            elif method == "DELETE":
                response = self.session.delete(
                    url, params=params, headers=headers, timeout=self.timeout
                )
            else:
                raise APIError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()

        except requests.exceptions.RequestException as e:
            raise APIError(f"API request failed: {e}") from e

        # Parse response
        try:
            return self._parse_response(response)
        except Exception as e:
            raise APIError(f"Failed to parse API response: {e}") from e

    def __repr__(self) -> str:
        """Readable representation."""
        return f"{self.name}(API: {self.base_url})"
