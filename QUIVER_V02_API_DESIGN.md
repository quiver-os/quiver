# Quiver v0.2: Pipeline-Centric API Design

**Status**: Design Document
**Target Release**: v0.2.0
**Breaking Changes**: Yes (deprecates `Morphism` as primary API)
**Migration Path**: Backward compatible with v0.1.x

---

## Executive Summary

Quiver v0.2 introduces a **pipeline-centric API** based on real-world feedback from the Threadbare project. The new API:

1. **Hides category theory terminology** - Users work with `operations`, `steps`, and `pipelines`
2. **Imports types from schemas** - No manual type definitions (OpenAPI, JSON Schema, databases)
3. **Maintains categorical rigor** - Pipeline API compiles to existing `Morphism` infrastructure
4. **Gradual learning curve** - Start simple, access advanced features when needed

**Key Design Principle**: *The user should never hear the word "morphism" unless they want to.*

---

## API Overview

### Core Concepts (User-Facing)

| Concept | Description | Example |
|---------|-------------|---------|
| **Operation** | A function that transforms data | `@operation` decorator or `Step` class |
| **Step** | Base class for stateful operations | `class FetchBills(Step)` |
| **Pipeline** | Composition of operations | `pipeline(op1, op2, op3)` |
| **Schema** | Type definitions imported from files | `from_openapi("api.yaml")` |

### What's Hidden (Implementation Detail)

| Internal Concept | User Equivalent | Visibility |
|-----------------|-----------------|------------|
| `Morphism` | `Operation` / `Step` | Advanced users only |
| `DataType` / `Ty` | Type string or schema import | Hidden by decorator |
| `ExecutionFunctor` | `pipeline.run()` | Hidden |
| `Effect` | `effects="network"` (string) | Simplified |
| `execute_impl()` | `run()` | Renamed |

---

## Module Structure

```
quiver/
├── __init__.py                 # Exports pipeline API by default
├── core/                       # Categorical machinery (unchanged)
│   ├── morphism.py
│   ├── types.py
│   ├── functor.py
│   └── ...
├── schema/                     # NEW: Schema integration
│   ├── __init__.py
│   ├── openapi.py             # Import from OpenAPI specs
│   ├── json_schema.py         # Import from JSON Schema
│   ├── database.py            # Import from database schemas
│   └── pydantic.py            # Import from Pydantic models
├── pipeline/                   # NEW: Pipeline API
│   ├── __init__.py
│   ├── operation.py           # @operation decorator
│   ├── step.py                # Step base class
│   ├── composition.py         # pipeline(), parallel(), batch()
│   └── effects.py             # Friendly effect names
└── compat/                     # NEW: v0.1 compatibility
    └── morphism.py            # Re-exports for backward compat
```

---

## 1. Schema Integration Module

### 1.1 OpenAPI Schema Import

**File**: `quiver/schema/openapi.py`

```python
"""Import types from OpenAPI/Swagger specifications."""

from typing import Dict, Any
from pathlib import Path
import yaml
from pydantic import create_model, Field
from quiver.core.types import DataType

class OpenAPISchema:
    """
    Schema loaded from OpenAPI specification.

    Automatically generates Quiver types from OpenAPI component schemas.

    Example:
        >>> api = from_openapi("legiscan_api.yaml")
        >>> Bill = api.types.Bill
        >>> Dataset = api.types.Dataset
        >>>
        >>> # Types have Pydantic validation
        >>> bill_data = Bill.validate({"id": 123, "title": "HB-1"})
    """

    def __init__(self, spec_path: str | Path):
        self.spec_path = Path(spec_path)
        with open(self.spec_path) as f:
            self.spec = yaml.safe_load(f)

        self.types = self._generate_types()
        self.endpoints = self._generate_endpoints()

    def _generate_types(self) -> Dict[str, DataType]:
        """Generate Quiver DataTypes from OpenAPI schemas."""
        types = {}

        # Extract component schemas (OpenAPI 3.0)
        schemas = self.spec.get("components", {}).get("schemas", {})

        for name, schema in schemas.items():
            # Convert OpenAPI schema to Pydantic model
            pydantic_model = self._schema_to_pydantic(name, schema)

            # Create Quiver DataType with Pydantic validation
            types[name] = DataType(name, schema=pydantic_model)

        return types

    def _schema_to_pydantic(self, name: str, schema: Dict[str, Any]):
        """Convert OpenAPI schema to Pydantic model."""
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        # Build field definitions
        fields = {}
        for prop_name, prop_schema in properties.items():
            prop_type = self._openapi_type_to_python(prop_schema)
            is_required = prop_name in required

            if is_required:
                fields[prop_name] = (prop_type, ...)
            else:
                fields[prop_name] = (prop_type, None)

        # Create Pydantic model dynamically
        return create_model(name, **fields)

    def _openapi_type_to_python(self, schema: Dict[str, Any]) -> type:
        """Map OpenAPI types to Python types."""
        type_mapping = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
        }

        openapi_type = schema.get("type", "string")

        # Handle arrays with item types
        if openapi_type == "array":
            items = schema.get("items", {})
            item_type = self._openapi_type_to_python(items)
            return list[item_type]  # Python 3.9+ syntax

        return type_mapping.get(openapi_type, str)

    def _generate_endpoints(self) -> Dict[str, Dict[str, Any]]:
        """Extract API endpoint information."""
        endpoints = {}

        paths = self.spec.get("paths", {})
        for path, methods in paths.items():
            for method, details in methods.items():
                if method.upper() in ["GET", "POST", "PUT", "DELETE"]:
                    operation_id = details.get("operationId", f"{method}_{path}")
                    endpoints[operation_id] = {
                        "path": path,
                        "method": method.upper(),
                        "parameters": details.get("parameters", []),
                        "request_body": details.get("requestBody"),
                        "responses": details.get("responses", {}),
                    }

        return endpoints

    def __getattr__(self, name: str):
        """Allow api.types.Bill syntax."""
        if name == "types":
            # Return namespace object
            class TypesNamespace:
                def __init__(self, types_dict):
                    self._types = types_dict

                def __getattr__(self, type_name):
                    if type_name in self._types:
                        return self._types[type_name]
                    raise AttributeError(f"Type '{type_name}' not found in schema")

                def __dir__(self):
                    return list(self._types.keys())

            return TypesNamespace(self.types)

        raise AttributeError(f"'{self.__class__.__name__}' has no attribute '{name}'")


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
        >>>
        >>> # Use in operations
        >>> @operation(input="Query", output=Bill)
        >>> def fetch_bill(query):
        >>>     return api_call(query)
    """
    return OpenAPISchema(spec_path)
```

### 1.2 JSON Schema Import

**File**: `quiver/schema/json_schema.py`

```python
"""Import types from JSON Schema definitions."""

from typing import Dict, Any
from pathlib import Path
import json
from pydantic import create_model
from quiver.core.types import DataType

class JSONSchema:
    """Schema loaded from JSON Schema file."""

    def __init__(self, schema_path: str | Path):
        self.schema_path = Path(schema_path)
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

        fields = {}
        for prop_name, prop_schema in properties.items():
            prop_type = self._json_type_to_python(prop_schema)
            is_required = prop_name in required

            fields[prop_name] = (prop_type, ... if is_required else None)

        return create_model(name, **fields)

    def _json_type_to_python(self, schema: Dict[str, Any]) -> type:
        """Map JSON Schema types to Python types."""
        type_mapping = {
            "string": str,
            "integer": int,
            "number": float,
            "boolean": bool,
            "array": list,
            "object": dict,
            "null": type(None),
        }

        json_type = schema.get("type", "string")

        if json_type == "array":
            items = schema.get("items", {})
            item_type = self._json_type_to_python(items)
            return list[item_type]

        return type_mapping.get(json_type, str)


def from_json_schema(schema_path: str | Path) -> JSONSchema:
    """Load types from JSON Schema file."""
    return JSONSchema(schema_path)
```

### 1.3 Database Schema Import

**File**: `quiver/schema/database.py`

```python
"""Import types from database schemas."""

from typing import Dict, Optional
from sqlalchemy import create_engine, MetaData, inspect
from pydantic import create_model
from quiver.core.types import DataType

class DatabaseSchema:
    """Schema loaded from database connection."""

    def __init__(self, connection_string: str, schema: Optional[str] = None):
        self.engine = create_engine(connection_string)
        self.metadata = MetaData()
        self.schema_name = schema

        self.tables = self._generate_types()

    def _generate_types(self) -> Dict[str, DataType]:
        """Generate types from database tables."""
        types = {}

        inspector = inspect(self.engine)
        table_names = inspector.get_table_names(schema=self.schema_name)

        for table_name in table_names:
            columns = inspector.get_columns(table_name, schema=self.schema_name)
            pydantic_model = self._table_to_pydantic(table_name, columns)
            types[table_name] = DataType(table_name, schema=pydantic_model)

        return types

    def _table_to_pydantic(self, table_name: str, columns: list):
        """Convert database table to Pydantic model."""
        fields = {}

        for column in columns:
            col_name = column["name"]
            col_type = self._sql_type_to_python(column["type"])
            nullable = column.get("nullable", True)

            fields[col_name] = (col_type, None if nullable else ...)

        return create_model(table_name.capitalize(), **fields)

    def _sql_type_to_python(self, sql_type) -> type:
        """Map SQLAlchemy types to Python types."""
        type_name = str(sql_type).upper()

        if "INT" in type_name or "SERIAL" in type_name:
            return int
        elif "FLOAT" in type_name or "DOUBLE" in type_name or "NUMERIC" in type_name:
            return float
        elif "BOOL" in type_name:
            return bool
        elif "JSON" in type_name:
            return dict
        else:  # VARCHAR, TEXT, etc.
            return str


def from_database(connection_string: str, schema: Optional[str] = None) -> DatabaseSchema:
    """
    Load types from database schema.

    Args:
        connection_string: SQLAlchemy connection string
        schema: Optional schema name (for multi-schema databases)

    Returns:
        DatabaseSchema with table types

    Example:
        >>> from quiver.schema import from_database
        >>> db = from_database("postgresql://localhost/threadbare")
        >>>
        >>> # Access table types
        >>> Bill = db.tables.bills
        >>> Legislator = db.tables.legislators
    """
    return DatabaseSchema(connection_string, schema)
```

### 1.4 Pydantic Model Import

**File**: `quiver/schema/pydantic.py`

```python
"""Import types from existing Pydantic models."""

from typing import Type
from pydantic import BaseModel
from quiver.core.types import DataType

def from_pydantic(model: Type[BaseModel]) -> DataType:
    """
    Create Quiver DataType from Pydantic model.

    Args:
        model: Pydantic model class

    Returns:
        DataType with schema validation

    Example:
        >>> from pydantic import BaseModel
        >>> from quiver.schema import from_pydantic
        >>>
        >>> class User(BaseModel):
        >>>     id: int
        >>>     name: str
        >>>
        >>> UserType = from_pydantic(User)
    """
    return DataType(model.__name__, schema=model)
```

---

## 2. Pipeline API

### 2.1 Operation Decorator

**File**: `quiver/pipeline/operation.py`

```python
"""Function decorator for creating operations."""

from typing import Callable, Any, Union
from quiver.core.morphism import Morphism
from quiver.core.types import DataType, Ty
from quiver.pipeline.effects import parse_effect

def operation(
    input: Union[str, type, DataType],
    output: Union[str, type, DataType],
    effects: str = "pure",
    cost: float = 0.0,
    latency: float = 0.0,
    name: str = None,
):
    """
    Decorator to create an operation from a function.

    Args:
        input: Input type (string name, Python type, or DataType)
        output: Output type (string name, Python type, or DataType)
        effects: Effect string ("pure", "network", "database", "io", etc.)
        cost: Estimated execution cost
        latency: Estimated latency in milliseconds
        name: Optional custom name (defaults to function name)

    Returns:
        Decorator that wraps function as Operation

    Example:
        >>> @operation(input="Query", output="Bills", effects="network")
        >>> def fetch_bills(query):
        >>>     return api.search(query)
        >>>
        >>> # Use in pipeline
        >>> result = fetch_bills.run({"state": "TX"})
    """
    def decorator(func: Callable) -> Morphism:
        # Convert input/output to DataType
        input_type = _to_datatype(input)
        output_type = _to_datatype(output)

        # Parse effect string to Effect enum
        effect_enum = parse_effect(effects)

        # Get function name
        op_name = name or func.__name__

        # Create morphism class dynamically
        class GeneratedOperation(Morphism):
            """Auto-generated operation from function."""

            effects = effect_enum
            default_cost = cost
            default_latency = latency

            def __init__(self):
                super().__init__(
                    name=op_name,
                    dom=input_type,
                    cod=output_type,
                    cost=cost,
                    latency=latency,
                )
                self._func = func

            def execute_impl(self, data: Any) -> Any:
                """Execute the wrapped function."""
                return self._func(data)

            def run(self, data: Any) -> Any:
                """Friendly alias for execute."""
                return self.execute(data)

            def __repr__(self):
                return f"Operation({op_name}: {input_type.name} → {output_type.name})"

        # Return instance (not class)
        return GeneratedOperation()

    return decorator


def _to_datatype(type_spec: Union[str, type, DataType]) -> DataType:
    """Convert type specification to DataType."""
    if isinstance(type_spec, DataType):
        return type_spec
    elif isinstance(type_spec, str):
        return Ty(type_spec)
    elif isinstance(type_spec, type):
        # Python type - create DataType with validation
        return Ty(type_spec.__name__, py_type=type_spec)
    else:
        raise TypeError(f"Invalid type specification: {type_spec}")
```

### 2.2 Step Base Class

**File**: `quiver/pipeline/step.py`

```python
"""Base class for pipeline steps."""

from typing import Any, Union
from quiver.core.morphism import Morphism
from quiver.core.types import DataType, Ty
from quiver.pipeline.effects import parse_effect

class Step(Morphism):
    """
    Base class for stateful pipeline steps.

    Subclass this for operations that need:
    - Configuration (API keys, URLs, parameters)
    - Stateful logic
    - Custom initialization

    Class Attributes:
        input_type: Input data type (str, type, or DataType)
        output_type: Output data type (str, type, or DataType)
        effects: Effect string ("pure", "network", "database", etc.)
        cost: Estimated execution cost
        latency: Estimated latency in ms

    Methods:
        run(data): Implement your logic here (replaces execute_impl)

    Example:
        >>> class FetchBills(Step):
        >>>     input_type = "Query"
        >>>     output_type = "Bills"
        >>>     effects = "network"
        >>>     cost = 1.0
        >>>     latency = 500
        >>>
        >>>     def __init__(self, api_key: str):
        >>>         super().__init__()
        >>>         self.api_key = api_key
        >>>
        >>>     def run(self, query):
        >>>         return api.search(query, key=self.api_key)
        >>>
        >>> fetch = FetchBills(api_key="abc123")
        >>> bills = fetch.run({"state": "TX"})
    """

    # Class attributes (set by subclass)
    input_type: Union[str, type, DataType] = None
    output_type: Union[str, type, DataType] = None
    effects: str = "pure"
    cost: float = 0.0
    latency: float = 0.0

    def __init__(self, name: str = None, **kwargs):
        """
        Initialize step.

        Args:
            name: Optional custom name (defaults to class name)
            **kwargs: Passed to Morphism constructor
        """
        # Validate class attributes
        if self.input_type is None or self.output_type is None:
            raise TypeError(
                f"{self.__class__.__name__} must define input_type and output_type\n\n"
                f"Example:\n"
                f"    class {self.__class__.__name__}(Step):\n"
                f"        input_type = 'Query'\n"
                f"        output_type = 'Bills'\n"
                f"        \n"
                f"        def run(self, data):\n"
                f"            return transformed_data\n"
            )

        # Convert types
        input_dt = _to_datatype(self.input_type)
        output_dt = _to_datatype(self.output_type)

        # Parse effects
        effect_enum = parse_effect(self.effects)

        # Initialize morphism
        super().__init__(
            name=name or self.__class__.__name__,
            dom=input_dt,
            cod=output_dt,
            cost=self.cost,
            latency=self.latency,
            **kwargs
        )

        # Set effects
        self.effects = effect_enum

    def run(self, data: Any) -> Any:
        """
        Run this step.

        Implement your transformation logic here.

        Args:
            data: Input data matching input_type

        Returns:
            Output data matching output_type
        """
        raise NotImplementedError(
            f"Implement run() method in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    def run(self, data):\n"
            f"        # Your transformation logic\n"
            f"        return transformed_data\n"
        )

    def execute_impl(self, data: Any) -> Any:
        """Execute (calls run())."""
        return self.run(data)


def _to_datatype(type_spec: Union[str, type, DataType]) -> DataType:
    """Convert type specification to DataType."""
    if isinstance(type_spec, DataType):
        return type_spec
    elif isinstance(type_spec, str):
        return Ty(type_spec)
    elif isinstance(type_spec, type):
        return Ty(type_spec.__name__, py_type=type_spec)
    else:
        raise TypeError(f"Invalid type specification: {type_spec}")
```

### 2.3 Pipeline Composition

**File**: `quiver/pipeline/composition.py`

```python
"""Pipeline composition functions."""

from typing import Union, List
from quiver.core.morphism import Morphism

def pipeline(*operations: Morphism, name: str = None) -> Morphism:
    """
    Compose operations into a pipeline.

    Operations are executed sequentially (op1 >> op2 >> op3).

    Args:
        *operations: Operations to compose
        name: Optional pipeline name

    Returns:
        Composed pipeline (Morphism)

    Example:
        >>> pipe = pipeline(
        >>>     fetch_bills,
        >>>     filter_active,
        >>>     enrich_sponsors,
        >>>     name="bill_processing"
        >>> )
        >>>
        >>> result = pipe.run(query)
    """
    if not operations:
        raise ValueError("pipeline() requires at least one operation")

    # Compose with >> operator
    composed = operations[0]
    for op in operations[1:]:
        composed = composed >> op

    # Set custom name if provided
    if name:
        composed.name = name

    return composed


def parallel(*operations: Morphism, name: str = None) -> Morphism:
    """
    Run operations in parallel.

    All operations receive the same input (or tuple of inputs).
    Outputs are collected as tuple.

    Args:
        *operations: Operations to run in parallel
        name: Optional name

    Returns:
        Parallel composition (Morphism)

    Example:
        >>> # Both fetch from same config
        >>> both = parallel(fetch_datasets, get_stored_hashes)
        >>> datasets, hashes = both.run(config)
        >>>
        >>> # Then combine results
        >>> compare = operation(
        >>>     input=(DatasetList, HashMapping),
        >>>     output=ChangedDatasets
        >>> )(lambda data: compare_fn(*data))
        >>>
        >>> pipe = pipeline(both, compare)
    """
    if not operations:
        raise ValueError("parallel() requires at least one operation")

    # Compose with @ operator (tensor product)
    composed = operations[0]
    for op in operations[1:]:
        composed = composed @ op

    if name:
        composed.name = name

    return composed


def batch(
    operation: Morphism,
    parallel_exec: bool = True,
    workers: int = None,
    fail_fast: bool = True,
    name: str = None,
) -> Morphism:
    """
    Create batch operation that processes lists.

    Converts operation A → B into List[A] → List[B].

    Args:
        operation: Single-item operation
        parallel_exec: Run items in parallel (default True for pure ops)
        workers: Number of parallel workers
        fail_fast: Stop on first error (default True)
        name: Optional custom name

    Returns:
        Batch operation (Morphism)

    Example:
        >>> fetch_one = operation(input="BillID", output="Bill")(fetch_fn)
        >>> fetch_many = batch(fetch_one, parallel_exec=True, workers=10)
        >>>
        >>> bill_ids = ["HB-1", "HB-2", "HB-3"]
        >>> bills = fetch_many.run(bill_ids)
    """
    from quiver.morphisms import Batch

    return Batch(
        operation,
        parallel=parallel_exec,
        fail_fast=fail_fast,
        name=name
    )
```

### 2.4 Friendly Effect Names

**File**: `quiver/pipeline/effects.py`

```python
"""Friendly effect name parsing."""

from quiver.effects import Effect

# Mapping from friendly names to Effect enums
EFFECT_MAP = {
    "pure": Effect.PURE,
    "io": Effect.IO,
    "file": Effect.IO,
    "network": Effect.NETWORK,
    "api": Effect.NETWORK | Effect.TIME,
    "database": Effect.DATABASE,
    "db": Effect.DATABASE,
    "random": Effect.RANDOM,
    "llm": Effect.NETWORK | Effect.RANDOM | Effect.TIME,
    "time": Effect.TIME,
}

def parse_effect(effect_str: str) -> Effect:
    """
    Parse friendly effect string to Effect enum.

    Args:
        effect_str: Comma-separated effect names

    Returns:
        Combined Effect enum

    Examples:
        >>> parse_effect("pure")
        Effect.PURE
        >>> parse_effect("network, time")
        Effect.NETWORK | Effect.TIME
        >>> parse_effect("api")
        Effect.NETWORK | Effect.TIME
    """
    if isinstance(effect_str, Effect):
        return effect_str

    # Split by comma and strip whitespace
    parts = [part.strip().lower() for part in effect_str.split(",")]

    # Combine effects
    combined = Effect.PURE
    for part in parts:
        if part in EFFECT_MAP:
            if combined == Effect.PURE:
                combined = EFFECT_MAP[part]
            else:
                combined = combined | EFFECT_MAP[part]
        else:
            raise ValueError(
                f"Unknown effect: '{part}'\n"
                f"Valid effects: {', '.join(EFFECT_MAP.keys())}"
            )

    return combined
```

---

## 3. Main Module Exports

**File**: `quiver/__init__.py` (updated)

```python
"""
Quiver v0.2: Pipeline-Centric Data Framework

Build type-safe data pipelines with operations, not morphisms.
"""

__version__ = "0.2.0"

# ============================================================
# PRIMARY API (Pipeline-Centric)
# ============================================================

from .pipeline import (
    # Core concepts
    operation,      # Decorator for functions
    Step,          # Base class for stateful operations
    pipeline,      # Sequential composition
    parallel,      # Parallel composition
    batch,         # List processing
)

from .schema import (
    # Schema imports
    from_openapi,
    from_json_schema,
    from_database,
    from_pydantic,
)

# ============================================================
# BACKWARD COMPATIBILITY (v0.1.x)
# ============================================================

from .core import (
    # Advanced users can still access core
    Morphism,
    DataType,
    Ty,
    I,
    execute,
    ExecutionFunctor,
)

from .effects import (
    Effect,
    IO,
    PURE,
    API_CALL,
    LLM_CALL,
    DB_READ,
    DB_WRITE,
)

# ============================================================
# UTILITIES
# ============================================================

from .cache import (
    CacheBackend,
    InMemoryCache,
    SQLiteCache,
)

# ============================================================
# EXPORTS
# ============================================================

__all__ = [
    # Primary API
    "operation",
    "Step",
    "pipeline",
    "parallel",
    "batch",

    # Schema integration
    "from_openapi",
    "from_json_schema",
    "from_database",
    "from_pydantic",

    # Core (backward compat)
    "Morphism",
    "DataType",
    "Ty",
    "I",
    "execute",

    # Effects
    "Effect",
    "IO",

    # Cache
    "CacheBackend",
    "InMemoryCache",
    "SQLiteCache",
]
```

---

## 4. Migration Guide (v0.1 → v0.2)

See `MIGRATION_V01_TO_V02.md` (to be created)

---

## 5. Example: Threadbare Conversion

### Before (v0.1 - Morphism API)

```python
from quiver import Morphism, Ty, Effect

# Manual type definitions
Query_T = Ty("Query")
Bills_T = Ty("Bills")

# Class-based morphism
class FetchBills(Morphism):
    effects = Effect.NETWORK | Effect.TIME
    default_cost = 1.0
    default_latency = 500

    def __init__(self, api_key: str):
        super().__init__(
            name="fetch_bills",
            dom=Query_T,
            cod=Bills_T
        )
        self.api_key = api_key

    def execute_impl(self, query):
        return api.search(query, key=self.api_key)

# Composition
fetch = FetchBills(api_key="...")
result = fetch.execute({"state": "TX"})
```

### After (v0.2 - Pipeline API)

```python
from quiver import Step, from_openapi

# Import types from API spec
legiscan = from_openapi("legiscan_api.yaml")
Bills = legiscan.types.Bills

# Step class
class FetchBills(Step):
    input_type = "Query"
    output_type = Bills
    effects = "api"
    cost = 1.0
    latency = 500

    def __init__(self, api_key: str):
        super().__init__()
        self.api_key = api_key

    def run(self, query):
        return api.search(query, key=self.api_key)

# Usage
fetch = FetchBills(api_key="...")
result = fetch.run({"state": "TX"})
```

---

## Next Steps

1. Implement `quiver/schema/` module
2. Implement `quiver/pipeline/` module
3. Write migration guide
4. Update documentation
5. Convert Threadbare to v0.2 API
