"""Import types from JSON Schema definitions."""

from typing import Dict, Any, Optional
from pathlib import Path
import json
from pydantic import create_model, Field
from quiver.core.types import DataType


class JSONSchema:
    """
    Schema loaded from JSON Schema file.

    Example:
        >>> from quiver.schema import from_json_schema
        >>> schema = from_json_schema("types.json")
        >>> User = schema.types.User
    """

    def __init__(self, schema_path: str | Path):
        """
        Load JSON Schema from file.

        Args:
            schema_path: Path to JSON Schema file
        """
        self.schema_path = Path(schema_path)

        if not self.schema_path.exists():
            raise FileNotFoundError(f"JSON Schema not found: {schema_path}")

        with open(self.schema_path) as f:
            self.schema = json.load(f)

        self.types = self._generate_types()

    def _generate_types(self) -> Dict[str, DataType]:
        """Generate types from JSON Schema definitions."""
        types = {}

        # JSON Schema can define types in "definitions" or "$defs"
        definitions = self.schema.get("definitions", {}) or self.schema.get("$defs", {})

        for name, schema in definitions.items():
            pydantic_model = self._json_schema_to_pydantic(name, schema)
            types[name] = DataType(name, schema=pydantic_model)

        return types

    def _json_schema_to_pydantic(self, name: str, schema: Dict[str, Any]):
        """Convert JSON Schema to Pydantic model."""
        properties = schema.get("properties", {})
        required = schema.get("required", [])
        description = schema.get("description", "")

        fields = {}
        for prop_name, prop_schema in properties.items():
            prop_type = self._json_type_to_python(prop_schema)
            prop_desc = prop_schema.get("description", "")
            is_required = prop_name in required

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

        model = create_model(name, **fields)
        if description:
            model.__doc__ = description

        return model

    def _json_type_to_python(self, schema: Dict[str, Any]) -> type:
        """Map JSON Schema types to Python types."""
        type_mapping = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "object": dict,
            "null": type(None),
        }

        json_type = schema.get("type", "string")

        if json_type == "array":
            items = schema.get("items", {})
            item_type = self._json_type_to_python(items)
            return list[item_type]

        return type_mapping.get(json_type, str)

    def __getattr__(self, name: str):
        """Allow schema.types.TypeName syntax."""
        if name == "types":
            class TypesNamespace:
                def __init__(self, types_dict):
                    self._types = types_dict

                def __getattr__(self, type_name):
                    if type_name in self._types:
                        return self._types[type_name]
                    raise AttributeError(
                        f"Type '{type_name}' not found.\n"
                        f"Available: {', '.join(self._types.keys())}"
                    )

                def __dir__(self):
                    return list(self._types.keys())

            return TypesNamespace(self.types)

        raise AttributeError(f"No attribute '{name}'")


def from_json_schema(schema_path: str | Path) -> JSONSchema:
    """
    Load types from JSON Schema file.

    Args:
        schema_path: Path to JSON Schema file

    Returns:
        JSONSchema with auto-generated types
    """
    return JSONSchema(schema_path)
