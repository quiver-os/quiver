"""
Type system for Quiver.

Wraps DisCoPy's monoidal.Ty with optional schema validation using Pydantic.
"""

from typing import Any, Dict, Optional

from discopy import monoidal
from pydantic import BaseModel, ValidationError


class DataType(monoidal.Ty):
    """
    Type wrapper for data flowing through morphisms.

    Extends DisCoPy's Ty with optional Pydantic schema validation.

    Examples:
        >>> User = DataType("User")
        >>> Order = DataType("Order")
        >>> UserOrders = User @ Order  # Tensor product

        >>> # With schema validation
        >>> UserSchema = DataType("User", schema=UserModel)
        >>> UserSchema.validate({"name": "Alice", "age": 30})
    """

    def __init__(
        self,
        name: str,
        py_type: Optional[type] = None,
        schema: Optional[type[BaseModel]] = None
    ):
        """
        Create a data type.

        Args:
            name: Type name (e.g., "User", "Bills", "Query")
            py_type: Optional Python type for input validation (int, str, dict, list, tuple, etc.)
            schema: Optional Pydantic model for runtime validation

        Examples:
            >>> Number = DataType("Number", int)
            >>> Text = DataType("Text", str)
            >>> Params = DataType("Params", dict)
            >>> UserData = DataType("UserData", schema=UserModel)
        """
        super().__init__(name)
        self.py_type = py_type
        self.schema = schema

    def validate(self, data: Any) -> Any:
        """
        Validate data against schema if provided.

        Args:
            data: Data to validate

        Returns:
            Validated data (Pydantic model instance if schema provided, otherwise unchanged)

        Raises:
            ValidationError: If data doesn't match schema
        """
        if self.schema is None:
            return data

        if isinstance(data, self.schema):
            return data

        # Parse and validate
        return self.schema.model_validate(data)

    def __repr__(self) -> str:
        """String representation."""
        schema_info = f" (schema={self.schema.__name__})" if self.schema else ""
        return f"DataType({self.name}{schema_info})"

    def __eq__(self, other: object) -> bool:
        """Equality comparison."""
        if not isinstance(other, DataType):
            return NotImplemented
        # Types are equal if names match (schema is for validation, not identity)
        return self.name == other.name

    def __hash__(self) -> int:
        """Hash for use in dicts/sets."""
        return hash(self.name)


# Convenience function for creating types
def Ty(
    name: str,
    py_type: Optional[type] = None,
    schema: Optional[type[BaseModel]] = None
) -> DataType:
    """
    Create a DataType.

    Alias for DataType constructor for brevity.

    Args:
        name: Type name
        py_type: Optional Python type for validation
        schema: Optional Pydantic schema

    Returns:
        DataType instance

    Examples:
        >>> Query = Ty("Query")
        >>> Number = Ty("Number", int)
        >>> Bills = Ty("Bills", schema=BillsSchema)
    """
    return DataType(name, py_type, schema)


# Monoidal unit type (identity for tensor product)
# In category theory, I ⊗ A ≅ A and A ⊗ I ≅ A
I = DataType.__new__(DataType)
monoidal.Ty.__init__(I)  # Initialize as empty Ty()
I.py_type = None
I.schema = None

# Make I a proper singleton - any attempt to create unit returns the same instance
_original_datatype_new = DataType.__new__


def _datatype_new_with_unit(cls, *args, **kwargs):
    """Override __new__ to return singleton I when name is empty."""
    if args and args[0] == "" or (not args and not kwargs):
        return I
    return _original_datatype_new(cls)


DataType.__new__ = _datatype_new_with_unit
