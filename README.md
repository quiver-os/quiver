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
from quiver import Morphism, Ty, execute

# Define types
Number = Ty("Number")
String = Ty("String")

# Create morphisms
class Double(Morphism):
    is_pure = True
    def execute_impl(self, data):
        return data * 2

class ToString(Morphism):
    is_pure = True
    def execute_impl(self, data):
        return str(data)

# Compose with >>
double = Double("double", Number, Number)
to_string = ToString("toString", Number, String)
pipeline = double >> to_string

# Execute
result = execute(pipeline, 5)  # "10"
```

## Features

- ✅ **Type-safe composition** via category theory
- ✅ **Sequential composition** with `>>`
- ✅ **Parallel composition** with `@`
- ✅ **Effect tracking** (pure vs effectful)
- ✅ **Resource tracking** (cost, latency)
- ✅ **Plugin system** for infinite extensibility

## Plugin Ecosystem

Quiver uses a plugin architecture to keep the core minimal:

```bash
# Install plugins as needed
pip install quiver-postgres  # PostgreSQL integration
pip install quiver-rest      # REST API client
pip install quiver-polars    # Polars dataframes
```

Plugins are auto-discovered and available immediately:

```python
from quiver import list_plugins

print(list_plugins())  # ['postgres', 'rest', 'polars']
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
| **Layer 5** | Traced (feedback, streaming) | 🚧 Planned |
| **Layer 6** | Bicategorical (optimization) | 🚧 Planned |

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
