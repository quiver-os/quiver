"""
Schema integration module for Quiver v0.2.

Import types from various schema sources instead of manual definition.

Supported Sources:
- OpenAPI/Swagger specifications
- JSON Schema files
- Database schemas (via SQLAlchemy)
- Pydantic models

Example:
    >>> from quiver.schema import from_openapi, from_database
    >>>
    >>> # Import types from API spec
    >>> api = from_openapi("legiscan_api.yaml")
    >>> Bill = api.types.Bill
    >>> Dataset = api.types.Dataset
    >>>
    >>> # Import types from database
    >>> db = from_database("postgresql://localhost/threadbare")
    >>> StoredBill = db.tables.bills
"""

from .openapi import from_openapi, OpenAPISchema
from .json_schema import from_json_schema, JSONSchema
from .pydantic import from_pydantic

# Database import is optional (requires SQLAlchemy)
try:
    from .database import from_database, DatabaseSchema
    __all__ = [
        "from_openapi",
        "from_json_schema",
        "from_database",
        "from_pydantic",
        "OpenAPISchema",
        "JSONSchema",
        "DatabaseSchema",
    ]
except ImportError:
    __all__ = [
        "from_openapi",
        "from_json_schema",
        "from_pydantic",
        "OpenAPISchema",
        "JSONSchema",
    ]
