# Quiver

**A Categorical Database Framework**

Unifies all data operations—API calls, database queries, ML models, LLM prompts—as morphisms in a category that compose via the `>>` operator.

[![Tests](https://github.com/yourusername/quiver/workflows/Tests/badge.svg)](https://github.com/yourusername/quiver/actions)
[![Coverage](https://codecov.io/gh/yourusername/quiver/branch/main/graph/badge.svg)](https://codecov.io/gh/yourusername/quiver)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Installation

```bash
pip install quiver
```

## Quick Start

```python
from quiver import DataType, Transform, execute

# Define types
Number = DataType("Number", int)
Text = DataType("Text", str)

# Create transforms (helper for simple functions)
def make_transform(name, dom, cod, fn):
    class T(Transform):
        def execute_impl(self, data): return fn(data)
    return T(name, dom, cod)

double = make_transform("double", Number, Number, lambda x: x * 2)
to_text = make_transform("to_text", Number, Text, lambda x: f"Result: {x}")

# Compose with >> (like Unix pipes!)
pipeline = double >> to_text

# Execute
result = execute(pipeline, 5)  # "Result: 10"
```

**That's it!** No category theory required. Just compose operations with `>>` like Unix pipes.

## Features

- ✅ **Simple composition** - Connect operations with `>>` (like Unix pipes)
- ✅ **Parallel execution** - Run operations concurrently with `parallel()`
- ✅ **Type safety** - Catch errors before execution
- ✅ **Built-in connectors** - PostgreSQL, REST APIs, OpenAI
- ✅ **Loops & iteration** - `repeat_until()` for pagination, polling, etc.
- ✅ **Stream processing** - Handle data one item at a time, memory-efficiently
- ✅ **Automatic optimization** - Make pipelines faster automatically
- ✅ **Pure Python** - No external dependencies except DisCoPy

**For Advanced Users:**
All features are built on solid category theory foundations (traced monoidal categories, bicategorical optimization). See `docs/theory/` for the mathematics.

## Built-in Connectors

Quiver includes essential connectors for common data sources:

```bash
# Install with connector dependencies
pip install quiver[db]   # PostgreSQL support
pip install quiver[llm]  # OpenAI support
pip install quiver[all]  # All optional dependencies
```

Use connectors to build real pipelines:

```python
from quiver import DataType, execute
from quiver.connectors import PostgresDB, RestAPI, OpenAIChat

# Create connectors
db = PostgresDB("postgresql://localhost/mydb")
api = RestAPI("https://api.example.com", api_key="...")
ai = OpenAIChat(api_key="...", model="gpt-4")

# Define types
UserId = DataType("UserId", int)
User = DataType("User", dict)

# Create morphisms
fetch_user = db.query_one("SELECT * FROM users WHERE id = %(id)s",
                           dom=UserId, cod=User)
enrich_user = api.get("/enrich/{id}", dom=User, cod=User)
summarize = ai.chat("Summarize: {data}", dom=User, cod=DataType("Summary", str))

# Compose and execute
pipeline = fetch_user >> enrich_user >> summarize
result = execute(pipeline, 123)
```

**Available Connectors:**
- **PostgreSQL** (`quiver.connectors.postgres`) - SQL queries with parameter binding
- **REST API** (`quiver.connectors.rest`) - GET/POST/PUT/DELETE with auth and retry
- **OpenAI** (`quiver.connectors.openai`) - Chat, completions, and embeddings

## Plugin Ecosystem

Quiver uses a plugin architecture for extensibility:

```bash
# Future plugins (community-developed)
pip install quiver-mongodb   # MongoDB integration
pip install quiver-polars    # Polars dataframes
pip install quiver-anthropic # Claude integration
```

Plugins are auto-discovered and available immediately:

```python
from quiver import list_plugins

print(list_plugins())  # ['mongodb', 'polars', 'anthropic']
```

## Development with Claude Code

This repository is optimized for development with Claude Code:

### Custom Agents

Run specialized agents for domain-specific help:

- **Category Theorist** - Validates categorical laws and DisCoPy usage
- **Plugin Architect** - Reviews plugin designs and ecosystem health

### Custom Commands

Use slash commands for common workflows:

```bash
/test                    # Run all tests
/test unit               # Run unit tests only
/test coverage           # Run with coverage report
/plugin-new postgres     # Scaffold a new plugin
```

### Getting Started

```bash
# Clone and enter directory
git clone https://github.com/yourusername/quiver.git
cd quiver

# Install dependencies
uv sync --extra dev

# Run tests
/test

# Start developing!
```

## Documentation

- [Getting Started](examples/) - Examples and tutorials
- [Plugin Development](docs/plugin_development.md) - Create your own plugins
- [Contributing](CONTRIBUTING.md) - Contribution guidelines
- [Changelog](CHANGELOG.md) - Version history

## Architecture

Quiver implements a 6-layer categorical architecture:

| Layer | Feature | Status |
|-------|---------|--------|
| **Layer 1** | Base Category (composition, identity) | ✅ Complete |
| **Layer 2** | Monoidal Structure (parallel `@`) | ✅ Complete |
| **Layer 3** | Effects (pure vs effectful) | ✅ Complete |
| **Layer 4** | Resources (cost, latency) | ✅ Complete |
| **Layer 5** | Traced (feedback, streaming) | ✅ Complete |
| **Layer 6** | Bicategorical (optimization) | ✅ Complete |

## Testing

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src/quiver --cov-report=html

# Run specific tests
uv run pytest tests/unit/test_plugins.py -v
```

Current coverage: **68%**

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Quick checklist:
- [ ] Tests pass (`uv run pytest`)
- [ ] Code formatted (`uv run black src/ tests/`)
- [ ] No lint errors (`uv run ruff check src/ tests/`)
- [ ] Documentation updated

## License

MIT License - see [LICENSE](LICENSE) file

## Credits

Built on [DisCoPy](https://discopy.org/) for categorical computing.

Inspired by:
- David Spivak's work on functorial data migration
- Categorical approaches to database theory
- The vision of a compositional semantic web

---

**Quiver** - Where everything composes! 🎯
