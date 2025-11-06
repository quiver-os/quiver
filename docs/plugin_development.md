# Quiver Plugin Development Guide

This guide explains how to create plugins for Quiver, extending it with new morphism types, backends, and capabilities.

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Plugin Structure](#plugin-structure)
4. [Versioning Strategy](#versioning-strategy)
5. [Publishing Plugins](#publishing-plugins)
6. [Best Practices](#best-practices)
7. [Examples](#examples)

## Overview

Quiver's plugin system enables:
- **Extensibility**: Add new morphism types without modifying core
- **Minimal Core**: Keep core dependencies small
- **Independent Development**: Plugins evolve separately from core
- **Community Ecosystem**: Anyone can publish `quiver-*` plugins

### Plugin Naming Convention

Official plugins follow the pattern: `quiver-<name>`

Examples:
- `quiver-postgres` - PostgreSQL integration
- `quiver-rest` - REST API client
- `quiver-polars` - Polars dataframes

## Quick Start

### 1. Create Plugin Package

```bash
# Create package structure
uv init --lib quiver-myplugin
cd quiver-myplugin
```

### 2. Define Plugin Class

```python
# src/quiver_myplugin/__init__.py
from quiver.plugins import QuiverPlugin
from quiver import Morphism, DataType

class MyMorphism(Morphism):
    """Your custom morphism."""

    is_pure = True

    def execute_impl(self, data):
        return {"custom": data}


class MyPlugin(QuiverPlugin):
    """My custom Quiver plugin."""

    @property
    def plugin_name(self) -> str:
        return "myplugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    @property
    def max_quiver_version(self) -> str | None:
        # During 0.x: pin to next minor
        return "0.2.0"
        # After 1.0: None (no upper bound)

    def get_morphism_types(self):
        return {
            "MyMorphism": MyMorphism,
        }

    def get_backend_types(self):
        return {}
```

### 3. Configure Entry Point

```toml
# pyproject.toml
[project]
name = "quiver-myplugin"
version = "0.1.0"
dependencies = [
    "quiver>=0.1.0,<0.2.0",
]

[project.entry-points."quiver.plugins"]
myplugin = "quiver_myplugin:MyPlugin"
```

### 4. Install and Use

```bash
# Install your plugin
pip install -e .

# Use it!
python3 -c "
from quiver.plugins import list_plugins
print(list_plugins())  # ['myplugin']
"
```

## Plugin Structure

### Required Methods

All plugins must inherit from `QuiverPlugin` and implement:

#### `plugin_name` (property)

Unique identifier for your plugin.

```python
@property
def plugin_name(self) -> str:
    return "postgres"
```

**Guidelines:**
- Lowercase, hyphen-separated
- Match package name (without `quiver-` prefix)
- Examples: `postgres`, `graphql`, `my-plugin`

#### `plugin_version` (property)

Plugin version following semantic versioning.

```python
@property
def plugin_version(self) -> str:
    return "0.1.0"
```

#### `min_quiver_version` (property)

Minimum Quiver version required.

```python
@property
def min_quiver_version(self) -> str:
    return "0.1.0"
```

#### `max_quiver_version` (property)

Maximum Quiver version (optional).

```python
@property
def max_quiver_version(self) -> str | None:
    return "0.2.0"  # Or None for no upper bound
```

#### `get_morphism_types()`

Return morphism types provided by plugin.

```python
def get_morphism_types(self) -> Dict[str, Type[Morphism]]:
    return {
        "PostgresQuery": PostgresQuery,
        "PostgresInsert": PostgresInsert,
    }
```

#### `get_backend_types()`

Return backend implementations.

```python
def get_backend_types(self) -> Dict[str, Type[Any]]:
    return {
        "postgres": PostgresBackend,
    }
```

### Optional Methods

#### `get_cache_backends()`

Provide cache backend implementations.

```python
def get_cache_backends(self) -> Dict[str, Type[Any]]:
    return {
        "redis": RedisCache,
    }
```

#### `get_dependencies()`

Declare required dependencies for better error messages.

```python
def get_dependencies(self) -> List[str]:
    return [
        "psycopg2-binary>=2.9.0",
        "sqlalchemy>=2.0.0",
    ]
```

#### `on_load()`

Hook called when plugin is registered.

```python
def on_load(self) -> None:
    # Initialize resources, validate environment
    if not os.getenv("POSTGRES_URL"):
        logger.warning("POSTGRES_URL not set")
```

#### `on_unload()`

Hook called when plugin is unregistered.

```python
def on_unload(self) -> None:
    # Cleanup resources
    self.connection_pool.close()
```

## Versioning Strategy

### During Quiver 0.x (Pre-1.0)

Pin to specific minor version:

```toml
dependencies = [
    "quiver>=0.1.0,<0.2.0",
]
```

```python
@property
def max_quiver_version(self) -> str | None:
    return "0.2.0"
```

**Rationale**: Breaking changes can happen in minor versions during 0.x.

### After Quiver 1.0

Pin to major version:

```toml
dependencies = [
    "quiver>=1.0.0,<2.0.0",
]
```

```python
@property
def max_quiver_version(self) -> str | None:
    return None  # No upper bound within major version
```

**Rationale**: Semantic versioning guarantees backward compatibility within major versions.

### Version Compatibility Matrix

| Quiver Version | Plugin Version Constraint | Example |
|----------------|--------------------------|---------|
| 0.1.x          | `>=0.1.0,<0.2.0`        | Conservative |
| 0.2.x          | `>=0.2.0,<0.3.0`        | Update per minor |
| 1.x.x          | `>=1.0.0,<2.0.0`        | Stable API |

### Handling Incompatibility

**If Quiver version is too old:**
```
PluginVersionError: Plugin 'postgres' requires Quiver >= 0.2.0, but you have 0.1.0.
Please upgrade Quiver: pip install --upgrade quiver
```

**If Quiver version is too new:**
```
Warning: Plugin 'postgres' is tested up to Quiver 0.2.0, but you have 0.3.0.
The plugin may not work correctly. Consider updating the plugin.
```

## Publishing Plugins

### 1. Package Structure

```
quiver-myplugin/
├── src/
│   └── quiver_myplugin/
│       ├── __init__.py      # Plugin class + exports
│       ├── morphisms.py     # Morphism implementations
│       ├── backend.py       # Backend implementation
│       └── utils.py         # Helper functions
├── tests/
│   ├── test_morphisms.py
│   └── test_integration.py
├── pyproject.toml
├── README.md
└── LICENSE
```

### 2. pyproject.toml Template

```toml
[project]
name = "quiver-myplugin"
version = "0.1.0"
description = "Description of what your plugin does"
readme = "README.md"
authors = [
    { name = "Your Name", email = "you@example.com" }
]
requires-python = ">=3.10"
license = { text = "MIT" }

dependencies = [
    "quiver>=0.1.0,<0.2.0",
    # Add your dependencies
    "some-library>=1.0.0",
]

[project.entry-points."quiver.plugins"]
myplugin = "quiver_myplugin:MyPlugin"

[project.optional-dependencies]
dev = [
    "pytest>=7.4.0",
    "pytest-cov>=4.1.0",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

### 3. Publishing to PyPI

```bash
# Build package
uv build

# Upload to PyPI
uv publish
```

### 4. README Template

```markdown
# quiver-myplugin

Description of your plugin.

## Installation

\`\`\`bash
pip install quiver-myplugin
\`\`\`

## Usage

\`\`\`python
from quiver_myplugin import MyMorphism

# Use your morphism
...
\`\`\`

## Configuration

Environment variables, configuration files, etc.

## License

MIT
```

## Best Practices

### 1. Error Messages

Provide helpful error messages:

```python
class PostgresQuery(Morphism):
    def execute_impl(self, data):
        if "query" not in data:
            raise ValueError(
                "PostgresQuery requires 'query' field in data.\n"
                "Example: {'query': 'SELECT * FROM users'}"
            )
```

### 2. Logging

Use Python's logging module:

```python
import logging

logger = logging.getLogger(__name__)

class MyPlugin(QuiverPlugin):
    def on_load(self):
        logger.info(f"Loaded {self.plugin_name} v{self.plugin_version}")
```

### 3. Testing

Test your plugin independently:

```python
# tests/test_morphisms.py
from quiver_myplugin import MyMorphism
from quiver import Ty, execute

def test_my_morphism():
    Input = Ty("Input")
    Output = Ty("Output")

    morph = MyMorphism("test", Input, Output)
    result = execute(morph, {"data": "test"})

    assert result == expected
```

### 4. Documentation

Document your morphisms:

```python
class PostgresQuery(Morphism):
    """
    Execute PostgreSQL query.

    Args:
        name: Morphism name
        dom: Domain type
        cod: Codomain type
        query: SQL query string
        connection: Database connection URL

    Examples:
        >>> query = PostgresQuery(
        ...     "fetch_users",
        ...     Query,
        ...     Users,
        ...     query="SELECT * FROM users WHERE active = true",
        ...     connection="postgresql://localhost/mydb"
        ... )
        >>> result = execute(query, {})
    """
```

### 5. Resource Cleanup

Always clean up resources:

```python
class MyPlugin(QuiverPlugin):
    def __init__(self):
        self.connection_pool = None

    def on_load(self):
        self.connection_pool = create_pool()

    def on_unload(self):
        if self.connection_pool:
            self.connection_pool.close()
```

## Examples

### Example 1: Simple Transform Plugin

```python
# src/quiver_transform/__init__.py
from quiver.plugins import QuiverPlugin
from quiver import Morphism, DataType

class Filter(Morphism):
    """Filter data based on predicate."""

    is_pure = True
    default_cost = 0.001
    default_latency = 1.0

    def execute_impl(self, data):
        predicate = self.params.get("predicate")
        if isinstance(data, list):
            return [item for item in data if predicate(item)]
        return data if predicate(data) else None


class TransformPlugin(QuiverPlugin):
    @property
    def plugin_name(self) -> str:
        return "transform"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    @property
    def max_quiver_version(self) -> str | None:
        return "0.2.0"

    def get_morphism_types(self):
        return {"Filter": Filter}

    def get_backend_types(self):
        return {}
```

### Example 2: Database Plugin with Backend

```python
# src/quiver_postgres/__init__.py
from quiver.plugins import QuiverPlugin
from quiver import Morphism, DataType
import psycopg2

class PostgresQuery(Morphism):
    """Execute PostgreSQL query."""

    is_pure = False
    default_cost = 0.1
    default_latency = 50.0

    def execute_impl(self, data):
        conn = psycopg2.connect(self.params["connection"])
        cursor = conn.execute(self.params["query"], data)
        result = cursor.fetchall()
        conn.close()
        return result


class PostgresBackend:
    """Backend for PostgreSQL operations."""

    def __init__(self, connection_url):
        self.connection_url = connection_url

    def execute(self, query, params):
        conn = psycopg2.connect(self.connection_url)
        cursor = conn.execute(query, params)
        result = cursor.fetchall()
        conn.close()
        return result


class PostgresPlugin(QuiverPlugin):
    @property
    def plugin_name(self) -> str:
        return "postgres"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    def get_morphism_types(self):
        return {"PostgresQuery": PostgresQuery}

    def get_backend_types(self):
        return {"postgres": PostgresBackend}

    def get_dependencies(self):
        return ["psycopg2-binary>=2.9.0"]
```

## Getting Help

- **Documentation**: https://docs.quiver.dev (coming soon)
- **GitHub Issues**: https://github.com/quiver/quiver/issues
- **Discord**: https://discord.gg/quiver (coming soon)

## Contributing

Contributions welcome! See [CONTRIBUTING.md](../CONTRIBUTING.md) for guidelines.
