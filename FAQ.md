# Frequently Asked Questions (FAQ)

## Getting Started

### How do I create a morphism?

Subclass `Morphism` and implement `execute_impl()`:

```python
from quiver import DataType, Morphism, execute

Number = DataType("Number", int)

class Double(Morphism):
    def __init__(self):
        super().__init__("double", Number, Number)

    def execute_impl(self, x):
        return x * 2

double = Double()
result = execute(double, 5)  # Returns 10
```

### What's the difference between `>>` and `@`?

- **`>>`** chains operations sequentially (like Unix pipes)
- **`@`** runs operations in parallel (tensor product)

```python
# Sequential: first double, then add 10
pipeline = double >> add_ten

# Parallel: run square and cube on same input simultaneously
both = square @ cube
result = execute(both, (5, 5))  # Returns (25, 125)
```

### Do I need to know category theory to use Quiver?

**No!** Use the Friendly API for an easier start:

```python
from quiver.friendly import repeat_until, stream, parallel

# No category theory needed - just intuitive names
result = repeat_until(condition, operation)(data)
```

The Technical API uses mathematical terms (`trace_until`, `TracedMorphism`) but provides the same functionality.

### How do I pass parameters to morphisms?

There are two ways:

**1. Constructor parameters (static):**
```python
class AddN(Morphism):
    def __init__(self, n):
        self.n = n
        super().__init__("add_n", Number, Number)

    def execute_impl(self, x):
        return x + self.n

add_five = AddN(5)
```

**2. Input data (dynamic):**
```python
# Pass as dict
result = execute(query, {"user_id": 123, "limit": 10})

# Or pass single value (wrapped as {"value": data})
result = execute(query, 123)
```

### What are effects and why do they matter?

Effects track side effects in your morphisms:

```python
from quiver.effects import Effect

class FetchAPI(Morphism):
    effects = Effect.NETWORK | Effect.TIME
    # ^ Tells Quiver this has network calls and variable timing
```

Effects enable:
- **Automatic optimization** - Pure morphisms can be parallelized
- **Caching** - Cache based on purity guarantees
- **Cost tracking** - Understand pipeline resource usage

Common effect combinations:
```python
Effect.PURE               # No side effects (safe to parallelize)
Effect.IO                 # File operations
Effect.NETWORK | Effect.TIME  # API calls (use API_CALL shorthand)
Effect.DATABASE           # Database queries
Effect.RANDOM             # Non-deterministic (e.g., LLM sampling)
```

## Composition

### Why does composition fail with "type mismatch"?

The codomain (output type) of the first morphism must match the domain (input type) of the second:

```python
# ❌ Won't work - User doesn't match String
fetch_user = FetchUser("fetch", UserId, User)      # UserId → User
parse_int = ParseInt("parse", String, Int)         # String → Int
pipeline = fetch_user >> parse_int  # ERROR: User ≠ String

# ✅ Works - insert a transform
user_to_string = UserSerializer("serialize", User, String)
pipeline = fetch_user >> user_to_string >> parse_int
```

### How do I debug a failed pipeline?

**Coming soon:** Debug mode that shows where failures occur:

```python
# Future feature
result = execute(pipeline, data, debug=True)
# Will print:
#   ✓ fetch_user: 50ms
#   ✓ enrich_user: 200ms
#   ✗ summarize: TypeError at line 42
```

**Current approach:** Test each morphism individually:

```python
# Test step by step
result1 = execute(fetch_user, user_id)
print(f"After fetch: {result1}")

result2 = execute(enrich_user, result1)
print(f"After enrich: {result2}")
```

### Can I compose morphisms from different connectors?

**Yes!** That's Quiver's superpower:

```python
from quiver.connectors import PostgresDB, RestAPI, OpenAIChat

db = PostgresDB("postgresql://localhost/mydb")
api = RestAPI("https://api.example.com")
llm = OpenAIChat(api_key="...")

# Compose database → API → LLM seamlessly
pipeline = (
    db.query_one("SELECT * FROM users WHERE id = %(id)s", ...) >>
    api.get("/enrich/{id}", ...) >>
    llm.chat("Summarize: {data}", ...)
)

result = execute(pipeline, {"id": 123})
```

## Connectors

### Which databases are supported?

Currently available:
- **PostgreSQL** - `quiver.connectors.PostgresDB`
- **Neo4j** - `quiver.connectors.Neo4jDB`

Install with:
```bash
pip install 'quiver[postgres]'  # PostgreSQL support
pip install 'quiver[neo4j]'     # Neo4j support
pip install 'quiver[db]'        # Both
```

Coming soon (via plugins):
- MongoDB
- SQLite
- Redis
- Elasticsearch

### How do I use the PostgreSQL connector?

```python
from quiver.connectors import PostgresDB
from quiver import DataType, execute

# Create database connection
db = PostgresDB("postgresql://user:pass@localhost/mydb")

# Define types
UserId = DataType("UserId", int)
User = DataType("User", dict)

# Create query morphism
fetch_user = db.query_one(
    "SELECT * FROM users WHERE id = %(id)s",
    dom=UserId,
    cod=User
)

# Execute
user = execute(fetch_user, {"id": 123})
```

### How do I make authenticated API calls?

```python
from quiver.morphisms import APIMorphism
from quiver import DataType

class GitHubAPI(APIMorphism):
    def __init__(self, token):
        super().__init__(
            name="github_user",
            base_url="https://api.github.com",
            dom=DataType("Username", str),
            cod=DataType("User", dict),
            headers={"Authorization": f"Bearer {token}"},
            retry_strategy="exponential",
            max_retries=3
        )

    def execute_impl(self, username):
        return self.get(f"/users/{username}")

# Use it
api = GitHubAPI(token="ghp_...")
user = execute(api, "octocat")
```

## Advanced Features

### What is `execute_io()` vs `execute()`?

Two interfaces for running morphisms:

**`execute_io()` - Pure (returns IO action):**
```python
action = morphism.execute_io(data)  # No execution yet!
# Compose actions purely
combined = action.map(lambda x: x * 2).flat_map(other_action)
# Execute when ready
result = combined.run()
```

**`execute()` - Impure (runs immediately):**
```python
result = execute(morphism, data)  # Executes now
```

Most users should use `execute()`. The IO monad is for advanced functional programming patterns.

### How do I process lists in batches?

Use the `Batch` morphism:

```python
from quiver import Batch, execute

# Single-item morphism
classify = LLMClassify("classify", Bill, Classification)

# Convert to batch processor: List[Bill] → List[Classification]
classify_batch = Batch(classify, parallel=False)  # Sequential for rate limits

# Process multiple items
bills = [bill1, bill2, bill3]
classifications = execute(classify_batch, bills)
```

Options:
- `parallel=True` - Parallel execution (for pure morphisms)
- `parallel=False` - Sequential (for rate-limited APIs)
- `fail_fast=True` - Stop on first error (default)
- `fail_fast=False` - Collect all errors

### How do I implement loops/iteration?

Use `repeat_until()` (or `trace_until()` in Technical API):

```python
from quiver.friendly import repeat_until

# Pagination example
def has_more_pages(response):
    return response.get("next_page") is not None

fetch_next_page = FetchPage(...)
all_pages = repeat_until(has_more_pages, fetch_next_page)

results = execute(all_pages, initial_request)
```

### How do I do streaming/incremental processing?

Use `stream()` (or `trace_stream()` in Technical API):

```python
from quiver.friendly import stream

# Process data incrementally
process_chunk = ProcessChunk(...)
streaming_pipeline = stream(process_chunk)

for result in execute(streaming_pipeline, data_stream):
    print(result)  # Results appear as they're ready
```

## Troubleshooting

### I get `NotImplementedError` - what do I do?

You need to implement `execute_impl()` in your morphism subclass:

```python
class MyMorphism(Transform):
    def execute_impl(self, data):
        # Your logic here
        return transformed_data
```

See the error message for a complete example specific to your morphism type.

### My pipeline is slow - how do I optimize?

1. **Check effects** - Pure morphisms can be parallelized:
   ```python
   # If your morphism is pure, mark it:
   class MyTransform(Transform):
       effects = Effect.PURE
   ```

2. **Use batch processing** - Process multiple items efficiently:
   ```python
   batch_morphism = Batch(inner, parallel=True)
   ```

3. **Use the optimizer** (Layer 6):
   ```python
   from quiver.optimizer import optimize
   optimized = optimize(pipeline)
   ```

4. **Add caching**:
   ```python
   from quiver.cache import InMemoryCache
   result = execute(morphism, data, cache=InMemoryCache())
   ```

### How do I track costs (LLM tokens, API calls)?

Cost tracking is built-in:

```python
from quiver import get_total_cost, execute

# Set cost on morphisms
classify.cost = 0.01  # $0.01 per call
llm_prompt.cost = 0.50  # $0.50 per prompt

# Execute pipeline
result = execute(pipeline, data)

# Get total cost
total = get_total_cost(pipeline)
print(f"Pipeline cost: ${total}")
```

### Module not found: psycopg2/neo4j/openai?

Install connector dependencies:

```bash
# Individual connectors
pip install 'quiver[postgres]'
pip install 'quiver[neo4j]'
pip install 'quiver[openai]'

# Or install all
pip install 'quiver[all]'
```

## Comparison with Other Tools

### How is Quiver different from Airflow/Prefect?

| Feature | Airflow/Prefect | Quiver |
|---------|----------------|--------|
| **Focus** | Task orchestration | Data transformation |
| **Composition** | DAGs (static) | Morphisms (composable) |
| **Type Safety** | No | Yes (at composition time) |
| **Optimization** | Manual | Automatic |
| **Scope** | Workflow scheduling | In-process pipelines |

**Use Airflow for:** Scheduling, distributed execution, monitoring
**Use Quiver for:** Composing data operations with mathematical guarantees

### How is Quiver different from Pandas?

| Feature | Pandas | Quiver |
|---------|--------|--------|
| **Focus** | Dataframe operations | Universal composition |
| **Type Safety** | No | Yes |
| **Scope** | Tables | Everything (APIs, DBs, LLMs, ML) |
| **Optimization** | Manual | Automatic |

**Use Pandas for:** Tabular data analysis
**Use Quiver for:** Composing heterogeneous operations (DB + API + LLM)

### How is Quiver different from LangChain?

| Feature | LangChain | Quiver |
|---------|-----------|--------|
| **Focus** | LLM applications | Universal data operations |
| **Abstraction** | Chains, Agents | Morphisms (category theory) |
| **Type Safety** | Limited | Strong |
| **Scope** | LLMs + tools | Everything |
| **Mathematical Foundation** | No | Yes (provably correct) |

**Use LangChain for:** Quick LLM prototypes
**Use Quiver for:** Production systems with formal guarantees

## Getting Help

### Where can I find more examples?

Check out the `examples/` directory:
- [`01_hello_quiver.py`](examples/01_hello_quiver.py) - Your first pipeline
- [`06_simple_friendly_api.py`](examples/06_simple_friendly_api.py) - No category theory needed
- [`05_connectors_end_to_end.py`](examples/05_connectors_end_to_end.py) - Real-world pipeline

### Where is the full documentation?

Documentation is organized by layer:
- **Getting Started**: `examples/` directory
- **API Reference**: Docstrings in source code
- **Theory**: `docs/theory/` (for mathematical foundations)
- **Plugin Development**: [`docs/plugin_development.md`](docs/plugin_development.md)
- **Contributing**: [`CONTRIBUTING.md`](CONTRIBUTING.md)

### How do I report a bug or request a feature?

1. **Check existing issues**: [GitHub Issues](https://github.com/yourusername/quiver/issues)
2. **Create new issue**: Provide minimal reproduction
3. **Contributing**: See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines

### How do I contribute?

We welcome contributions! See [CONTRIBUTING.md](CONTRIBUTING.md) for:
- Development setup
- Testing guidelines
- Code style
- PR process

Quick checklist:
```bash
# Tests pass
uv run pytest

# Code formatted
uv run black src/ tests/

# No lint errors
uv run ruff check src/ tests/
```

## Philosophy

### Why category theory?

Category theory provides:
1. **One abstraction for everything** - No framework sprawl
2. **Type safety** - Catch errors at composition time
3. **Automatic optimization** - Rewrite rules are provably correct
4. **Visual debugging** - String diagrams show data flow
5. **Systematic complexity handling** - Edge cases become first-class

### What problems does Quiver solve?

**Modern data infrastructure is complex:**
- 7+ layers of abstraction
- Runtime errors when types don't match
- Black-box debugging
- Manual optimization
- No formal guarantees

**Quiver unifies everything under morphisms:**
- Database queries, API calls, ML models, LLM prompts - all morphisms
- Compose with `>>` operator
- Types checked at composition time
- Automatic optimization with mathematical guarantees

### Is Quiver production-ready?

**Status:** Early development (v0.1.0)

**What works:**
- Core composition (`>>`, `@`)
- Effect tracking
- PostgreSQL, Neo4j connectors
- Batch processing
- Loops/streaming (traced monoidal categories)
- 258 tests passing, 81% coverage

**What's coming:**
- More connectors (MongoDB, Redis, etc.)
- Advanced optimizer (Layer 6)
- Better error messages
- Performance improvements
- 1.0 release

**Use for:** Prototypes, research, experimentation
**Wait for 1.0 before:** Production systems with high reliability requirements

---

**Still have questions?** [Open an issue](https://github.com/yourusername/quiver/issues) - we're here to help!
