"""Import types from OpenAPI/Swagger specifications."""

from typing import Dict, Any, Optional
from pathlib import Path
import yaml
import json
from pydantic import create_model, Field
from quiver.core.types import DataType


class OpenAPISchema:
    """
    Schema loaded from OpenAPI specification.

    Automatically generates Quiver types from OpenAPI component schemas.

    Example:
        >>> from quiver.schema import from_openapi
        >>> api = from_openapi("legiscan_api.yaml")
        >>>
        >>> # Access auto-generated types
        >>> Bill = api.types.Bill
        >>> Dataset = api.types.Dataset
        >>>
        >>> # Types have Pydantic validation
        >>> bill_data = {"id": 123, "title": "HB-1", "state": "TX"}
        >>> validated = Bill.validate(bill_data)
    """

    def __init__(self, spec_path: str | Path):
        """
        Load OpenAPI schema from file.

        Args:
            spec_path: Path to OpenAPI YAML or JSON file

        Raises:
            FileNotFoundError: If spec file doesn't exist
            ValueError: If spec file is invalid
        """
        self.spec_path = Path(spec_path)

        if not self.spec_path.exists():
            raise FileNotFoundError(f"OpenAPI spec not found: {spec_path}")

        # Load spec (YAML or JSON)
        with open(self.spec_path) as f:
            if self.spec_path.suffix in [".yaml", ".yml"]:
                self.spec = yaml.safe_load(f)
            elif self.spec_path.suffix == ".json":
                self.spec = json.load(f)
            else:
                raise ValueError(f"Unsupported file type: {self.spec_path.suffix}")

        # Generate types from schemas
        self.types = self._generate_types()

        # Extract endpoint information (for documentation/reference)
        self.endpoints = self._generate_endpoints()

    def _generate_types(self) -> Dict[str, DataType]:
        """Generate Quiver DataTypes from OpenAPI schemas."""
        types = {}

        # Extract component schemas (OpenAPI 3.0)
        schemas = self.spec.get("components", {}).get("schemas", {})

        # Also check OpenAPI 2.0 location
        if not schemas:
            schemas = self.spec.get("definitions", {})

        for name, schema in schemas.items():
            # Convert OpenAPI schema to Pydantic model
            pydantic_model = self._schema_to_pydantic(name, schema)

            # Create Quiver DataType with Pydantic validation
            types[name] = DataType(name, schema=pydantic_model)

        return types

    def _schema_to_pydantic(self, name: str, schema: Dict[str, Any]):
        """
        Convert OpenAPI schema to Pydantic model.

        Args:
            name: Schema name
            schema: OpenAPI schema definition

        Returns:
            Pydantic model class
        """
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        description = schema.get("description", "")

        # Build field definitions
        fields = {}
        for prop_name, prop_schema in properties.items():
            prop_type = self._openapi_type_to_python(prop_schema)
            prop_desc = prop_schema.get("description", "")
            is_required = prop_name in required

            # Create field with metadata
            if is_required:
                if prop_desc:
                    fields[prop_name] = (prop_type, Field(..., description=prop_desc))
                else:
                    fields[prop_name] = (prop_type, ...)
            else:
                if prop_desc:
                    fields[prop_name] = (Optional[prop_type], Field(None, description=prop_desc))
                else:
                    fields[prop_name] = (Optional[prop_type], None)

        # Create Pydantic model dynamically
        model = create_model(name, **fields)

        # Add docstring
        if description:
            model.__doc__ = description

        return model

    def _openapi_type_to_python(self, schema: Dict[str, Any]) -> type:
        """
        Map OpenAPI types to Python types.

        Args:
            schema: OpenAPI property schema

        Returns:
            Python type
        """
        type_mapping = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "object": dict,
            "null": type(None),
        }

        openapi_type = schema.get("type", "string")

        # Handle arrays with item types
        if openapi_type == "array":
            items = schema.get("items", {})
            item_type = self._openapi_type_to_python(items)
            return list[item_type]

        # Handle string formats
        if openapi_type == "string":
            fmt = schema.get("format")
            if fmt == "date-time":
                from datetime import datetime
                return datetime
            elif fmt == "date":
                from datetime import date
                return date

        # Handle integer formats
        if openapi_type == "integer":
            fmt = schema.get("format")
            if fmt == "int64":
                return int  # Python int is arbitrary precision

        # Handle enums
        if "enum" in schema:
            # For now, just use the base type
            # Could create proper Enum classes in the future
            pass

        return type_mapping.get(openapi_type, str)

    def _generate_endpoints(self) -> Dict[str, Dict[str, Any]]:
        """
        Extract API endpoint information.

        Returns:
            Dictionary mapping operation IDs to endpoint details
        """
        endpoints = {}

        paths = self.spec.get("paths", {})
        for path, methods in paths.items():
            for method, details in methods.items():
                if method.upper() in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                    operation_id = details.get("operationId", f"{method}_{path}")
                    endpoints[operation_id] = {
                        "path": path,
                        "method": method.upper(),
                        "summary": details.get("summary", ""),
                        "description": details.get("description", ""),
                        "parameters": details.get("parameters", []),
                        "request_body": details.get("requestBody"),
                        "responses": details.get("responses", {}),
                    }

        return endpoints

    def __getattr__(self, name: str):
        """Allow api.types.Bill syntax via attribute access."""
        if name == "types":
            # Return namespace object for type access
            class TypesNamespace:
                """Namespace for accessing schema types."""

                def __init__(self, types_dict):
                    self._types = types_dict

                def __getattr__(self, type_name):
                    if type_name in self._types:
                        return self._types[type_name]
                    raise AttributeError(
                        f"Type '{type_name}' not found in schema.\n"
                        f"Available types: {', '.join(self._types.keys())}"
                    )

                def __dir__(self):
                    return list(self._types.keys())

            return TypesNamespace(self.types)

        raise AttributeError(f"'{self.__class__.__name__}' has no attribute '{name}'")

    def __repr__(self) -> str:
        """String representation."""
        return f"OpenAPISchema({self.spec_path}, {len(self.types)} types)"


def from_openapi(spec_path: str | Path) -> OpenAPISchema:
    """
    Load types from OpenAPI specification.

    Args:
        spec_path: Path to OpenAPI YAML/JSON file

    Returns:
        OpenAPISchema with auto-generated types

    Example:
        >>> from quiver.schema import from_openapi
        >>> api = from_openapi("legiscan_api.yaml")
        >>>
        >>> # Access types
        >>> Bill = api.types.Bill
        >>> Dataset = api.types.Dataset
        >>> SearchResult = api.types.SearchResult
        >>>
        >>> # Use in operations
        >>> from quiver import operation
        >>> @operation(input="Query", output=Bill)
        >>> def fetch_bill(query):
        >>>     return api_call(query)
    """
    return OpenAPISchema(spec_path)
