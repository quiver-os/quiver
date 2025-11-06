# Quiver

**Category Theory for Data Infrastructure**

One mathematical abstraction—morphisms—composes everything: database queries, API calls, ML models, LLM prompts, stream processing, and more. No abstraction hell. Just elegant composition with formal correctness guarantees.

[![Tests](https://github.com/yourusername/quiver/workflows/Tests/badge.svg)](https://github.com/yourusername/quiver/actions)
[![Coverage](https://codecov.io/gh/yourusername/quiver/branch/main/graph/badge.svg)](https://codecov.io/gh/yourusername/quiver)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Installation

```bash
pip install quiver
```

## 1-Minute Quickstart

```python
from quiver import DataType, Morphism, execute

# Define types
Number = DataType("Number", int)

# Create a morphism (transformation)
class Double(Morphism):
    def __init__(self):
        super().__init__("double", Number, Number)

    def execute_impl(self, x):
        return x * 2

# Execute
double = Double()
result = execute(double, 5)
print(result)  # Output: 10

# Compose morphisms with >>
class AddTen(Morphism):
    def __init__(self):
        super().__init__("add_ten", Number, Number)

    def execute_impl(self, x):
        return x + 10

# Type-safe composition
pipeline = Double() >> AddTen()  # Number → Number → Number
result = execute(pipeline, 5)
print(result)  # Output: 20
```

**That's it!** You just composed your first morphisms. No dependencies, no setup. [See more examples →](examples/)

## Full Example: Real-World Pipeline

```python
from quiver import DataType, Transform, execute
from quiver.connectors import PostgresDB, RestAPI, OpenAI

# Define types
UserId = DataType("UserId", int)
User = DataType("User", dict)
Summary = DataType("Summary", str)

# Compose database, API, and LLM operations
db = PostgresDB("postgresql://localhost/mydb")
api = RestAPI("https://api.example.com", api_key="...")
llm = OpenAI("gpt-4", api_key="...")

# Create morphisms
fetch_user = db.query_one("SELECT * FROM users WHERE id = %(id)s",
                          dom=UserId, cod=User)
enrich_profile = api.get("/enrich/{id}", dom=User, cod=User)
summarize = llm.chat("Summarize this user profile: {data}",
                     dom=User, cod=Summary)

# Compose with >> - types are checked at composition time!
pipeline = fetch_user >> enrich_profile >> summarize

# Execute
result = execute(pipeline, 123)  # Fetches, enriches, summarizes user 123
```

**That's it!** Database queries, API calls, and LLM prompts compose with the same operator. Type safety is automatic. Visual debugging with string diagrams.

## Examples

New to Quiver? Start here:
- [Hello Quiver](examples/01_hello_quiver.py) - Your first pipeline (5 minutes)
- [Friendly API](examples/06_simple_friendly_api.py) - No category theory needed
- [Real World](examples/05_connectors_end_to_end.py) - Database → API → LLM

[Browse all examples →](examples/) | [FAQ →](FAQ.md)

## Why Quiver?

**Modern data infrastructure is plagued by complexity:**
- Frameworks stack abstractions on abstractions (7+ layers deep)
- Runtime errors when types don't match
- Black-box debugging when things break
- Manual optimization and cost tracking
- No formal guarantees

**Quiver solves this with one mathematical primitive:**

Category theory gives us **morphisms**—transformations with well-defined inputs and outputs. All operations are morphisms:
- Database query: `UserId → User`
- API call: `Request → Response`
- LLM prompt: `Text → Text`
- ML model: `Features → Prediction`
- Stream processor: `Stream[A] → Stream[B]`

Compose them with `>>`. Category theory **enforces correctness**:
- ✅ **Type safety** - Codomain of `f` must match domain of `g` in `f >> g`
- ✅ **Automatic optimization** - Rewrite rules make pipelines faster
- ✅ **Visual debugging** - String diagrams show data flow
- ✅ **Systematic edge case handling** - Category theory's superpower
- ✅ **One abstraction for everything** - No framework sprawl

## Core Capabilities

- **Composition** - `>>` operator composes any data operations (like Unix pipes)
- **Parallel execution** - `@` operator runs operations concurrently
- **Loops & feedback** - `repeat_until()` for pagination, polling, iteration
- **Stream processing** - Memory-efficient processing with `stream()`
- **Connectors** - PostgreSQL, REST APIs, OpenAI (more coming)
- **Optimization** - Automatic pipeline rewriting (fusion, pushdown, etc.)
- **Cost tracking** - Built-in monitoring of LLM costs, API usage, latency
- **Friendly & Technical APIs** - Beginner-friendly names or category theory terms

**Built on solid mathematics:**
All features derive from category theory (traced monoidal categories, bicategorical optimization, string diagrams). See `docs/theory/` for details.

## Use Cases

**Quiver excels at composing complex data operations:**

### LLM Applications
- RAG pipelines: `load_docs >> chunk >> vectorize >> retrieve >> llm`
- Multi-agent systems: Compose agents with formal tool calling
- Production LLM systems with cost tracking and optimization

### Data Infrastructure
- ETL pipelines: `extract >> transform >> load` with type safety
- Real-time analytics: Stream processing with state management
- Multi-database queries: Compose across PostgreSQL, MongoDB, etc.

### Bioinformatics & Scientific Computing
- Compose biomedical APIs (UniProt, PubMed, etc.)
- Integrate ontologies (OBO files) with systematic edge case handling
- Build reproducible analysis pipelines with formal verification

### MLOps
- Feature engineering pipelines with automatic optimization
- Model composition: `preprocess >> model_a >> model_b >> postprocess`
- A/B testing with parallel execution

**The key:** Category theory systematically handles complexity. One abstraction scales from simple scripts to production systems.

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

- [FAQ](FAQ.md) - Frequently asked questions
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

Current coverage: **79%** (149/151 tests passing)

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

Quick checklist:
- [ ] Tests pass (`uv run pytest`)
- [ ] Code formatted (`uv run black src/ tests/`)
- [ ] No lint errors (`uv run ruff check src/ tests/`)
- [ ] Documentation updated

## License

MIT License - see [LICENSE](LICENSE) file

## The Vision

**Category theory revolutionized mathematics.** It can revolutionize data infrastructure too.

Quiver brings categorical thinking to:
- **DevOps** - Compose infrastructure as morphisms
- **MLOps** - Type-safe model pipelines with automatic optimization
- **LLM Systems** - Production-ready agents without framework abstraction hell
- **Scientific Computing** - Reproducible pipelines with formal verification
- **Data Engineering** - ETL with mathematical guarantees

**One abstraction. Infinite compositions. Zero abstraction hell.**

## Credits

Built on [DisCoPy](https://discopy.org/) for categorical computing.

Inspired by:
- David Spivak's work on functorial data migration and categorical databases
- Category theory's power to systematically handle complexity
- The vision of bringing mathematical rigor to data infrastructure

---

**Quiver** - Category theory for data infrastructure. Where everything composes. 🎯
