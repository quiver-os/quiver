"""Import types from existing Pydantic models."""

from typing import Type
from pydantic import BaseModel
from quiver.core.types import DataType


def from_pydantic(model: Type[BaseModel], name: str = None) -> DataType:
    """
    Create Quiver DataType from Pydantic model.

    Args:
        model: Pydantic model class
        name: Optional custom type name (defaults to model.__name__)

    Returns:
        DataType with schema validation

    Example:
        >>> from pydantic import BaseModel
        >>> from quiver.schema import from_pydantic
        >>>
        >>> class User(BaseModel):
        >>>     id: int
        >>>     name: str
        >>>     email: str
        >>>
        >>> UserType = from_pydantic(User)
        >>>
        >>> # Use in operations
        >>> from quiver import operation
        >>> @operation(input="UserID", output=UserType)
        >>> def fetch_user(user_id):
        >>>     return {"id": user_id, "name": "Alice", "email": "alice@example.com"}
    """
    type_name = name or model.__name__
    return DataType(type_name, schema=model)
