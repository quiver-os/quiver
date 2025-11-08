# Quiver API Reference

Complete API reference for Quiver morphisms, types, and utilities.

## Table of Contents

1. [Core Module](#core-module)
2. [Morphisms Module](#morphisms-module)
3. [Connectors Module](#connectors-module)
4. [Traced Module](#traced-module)
5. [Effects Module](#effects-module)
6. [Cache Module](#cache-module)
7. [Optimizer Module](#optimizer-module)

---

## Core Module

### `quiver.core.morphism.Morphism[S, T]`

Base class for all morphisms.

**Type Parameters:**
- `S`: Source type
- `T`: Target type

**Attributes:**
- `name: str` - Morphism name
- `source_type: DataType[S]` - Input type
- `target_type: DataType[T]` - Output type
- `effects: Effect` - Declared side effects

**Properties:**
- `is_deterministic: bool` - True if `Effect.RANDOM` not in effects

**Methods:**

```python
def execute(self, data: S) -> T:
    """Execute morphism on input data."""

def execute_impl(self, data: S) -> T:
    """Override this to implement morphism logic."""

def estimate_cost(self, data: S) -> CostEstimate:
    """Estimate execution cost (tokens, API calls, etc.)."""

def __rshift__(self, other: Morphism[T, U]) -> Morphism[S, U]:
    """Sequential composition: self >> other"""

def __matmul__(self, other: Morphism[S2, T2]) -> Morphism[S @ S2, T @ T2]:
    """Parallel composition: self @ other"""
```

**Example:**

```python
class MyMorphism(Morphism[int, str]):
    effects = Effect.PURE

    def __init__(self):
        super().__init__("my_morphism", IntType, StrType)

    def execute_impl(self, data: int) -> str:
        return str(data)
```

---

### `quiver.core.types.DataType[T]`

Type wrapper for morphisms.

**Constructor:**

```python
DataType(name: str, python_type: type)
```

**Attributes:**
- `name: str` - Type name
- `python_type: type` - Corresponding Python type

**Methods:**

```python
def __matmul__(self, other: DataType) -> ProductType:
    """Product type: A @ B"""

def __add__(self, other: DataType) -> SumType:
    """Sum type: A + B"""
```

**Built-in Types:**

```python
from quiver.core.types import IntType, StrType, FloatType, BoolType

# Or create custom:
PersonType = DataType("Person", Person)
```

---

## Morphisms Module

### `quiver.morphisms.Transform`

General-purpose transformation morphism.

**Constructor:**

```python
Transform(
    name: str,
    source: DataType[S],
    target: DataType[T],
    func: Callable[[S], T],
    effects: Effect = Effect.PURE
)
```

**Example:**

```python
double = Transform("double", IntType, IntType, lambda x: x * 2)
result = double.execute(5)  # 10
```

---

### `quiver.morphisms.Map`

Apply morphism to each element of collection.

**Constructor:**

```python
Map(morphism: Morphism[S, T])
```

**Type Signature:**
- Input: `list[S]`
- Output: `list[T]`

**Example:**

```python
double = Transform("double", IntType, IntType, lambda x: x * 2)
map_double = Map(double)
result = map_double.execute([1, 2, 3])  # [2, 4, 6]
```

---

### `quiver.morphisms.Filter`

Filter collection based on predicate.

**Constructor:**

```python
Filter(
    element_type: DataType[T],
    predicate: Callable[[T], bool],
    name: str = "filter"
)
```

**Type Signature:**
- Input: `list[T]`
- Output: `list[T]`

**Example:**

```python
is_even = lambda x: x % 2 == 0
filter_even = Filter(IntType, is_even)
result = filter_even.execute([1, 2, 3, 4])  # [2, 4]
```

---

### `quiver.morphisms.Reduce`

Reduce collection to single value.

**Constructor:**

```python
Reduce(
    element_type: DataType[T],
    result_type: DataType[R],
    func: Callable[[R, T], R],
    initial: R,
    name: str = "reduce"
)
```

**Type Signature:**
- Input: `list[T]`
- Output: `R`

**Example:**

```python
sum_ints = Reduce(
    IntType,
    IntType,
    lambda acc, x: acc + x,
    initial=0
)
result = sum_ints.execute([1, 2, 3, 4])  # 10
```

---

### `quiver.morphisms.ParallelMap`

Map morphism in parallel.

**Constructor:**

```python
ParallelMap(
    morphism: Morphism[S, T],
    max_workers: int = None,
    name: str = "parallel_map"
)
```

**Parameters:**
- `max_workers`: Maximum thread pool size (defaults to CPU count)

**Example:**

```python
expensive = Transform("expensive", IntType, IntType, slow_function)
parallel = ParallelMap(expensive, max_workers=4)
result = parallel.execute([1, 2, 3, 4])  # Parallel execution
```

---

### `quiver.morphisms.ReadFile`

Read file from filesystem.

**Constructor:**

```python
ReadFile(
    path: str,
    format: str = "text",  # "text", "json", "csv", "binary"
    encoding: str = "utf-8",
    name: str = "read_file"
)
```

**Effects:** `Effect.IO`

**Example:**

```python
read_csv = ReadFile("data.csv", format="csv")
df = read_csv.execute(None)
```

---

### `quiver.morphisms.WriteFile`

Write file to filesystem.

**Constructor:**

```python
WriteFile(
    path: str,
    format: str = "text",  # "text", "json", "csv", "binary"
    encoding: str = "utf-8",
    name: str = "write_file"
)
```

**Effects:** `Effect.IO`

**Example:**

```python
write_csv = WriteFile("output.csv", format="csv")
write_csv.execute(dataframe)
```

---

### `quiver.morphisms.CachedMorphism`

Wrap morphism with caching.

**Constructor:**

```python
CachedMorphism(
    inner: Morphism[S, T],
    cache: CacheBackend,
    ttl: Optional[int] = None,  # Time-to-live in seconds
    key_func: Optional[Callable[[S], str]] = None
)
```

**Raises:**
- `ValueError` if `inner.is_deterministic == False`

**Example:**

```python
from quiver.cache import InMemoryCache

expensive = Transform("expensive", IntType, IntType, expensive_func)
cache = InMemoryCache()
cached = CachedMorphism(expensive, cache, ttl=3600)

result1 = cached.execute(5)  # Computed
result2 = cached.execute(5)  # From cache
```

---

## Connectors Module

### `quiver.connectors.OpenAIChat`

OpenAI Chat API connector.

**Constructor:**

```python
OpenAIChat(
    api_key: str,
    model: str = "gpt-4",
    temperature: float = 0.7,
    max_tokens: Optional[int] = None,
    system_prompt: Optional[str] = None,
    name: str = "openai_chat"
)
```

**Type Signature:**
- Input: `str` (user message)
- Output: `str` (assistant response)

**Effects:** `Effect.NETWORK | Effect.RANDOM | Effect.TIME`

**Properties:**
- `is_deterministic: bool` - True if `temperature == 0.0`

**Example:**

```python
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0  # Deterministic
)

response = llm.execute("What is 2+2?")
```

---

### `quiver.connectors.APICall`

Generic HTTP API caller.

**Constructor:**

```python
APICall(
    name: str,
    url: str,  # Can include {param} placeholders
    method: str = "GET",  # "GET", "POST", "PUT", "DELETE"
    headers: Optional[dict] = None,
    source: Optional[DataType] = None,
    target: Optional[DataType] = None,
    timeout: int = 30
)
```

**Effects:** `Effect.NETWORK`

**Example:**

```python
get_user = APICall(
    name="get_user",
    url="https://api.example.com/users/{id}",
    method="GET"
)

user = get_user.execute({"id": 123})
```

---

### `quiver.connectors.DatabaseRead`

Read from database.

**Constructor:**

```python
DatabaseRead(
    name: str,
    config: dict  # Database configuration
)
```

**Config keys:**
- `type`: "postgresql", "mysql", "sqlite", "mongodb"
- `host`: Database host
- `database`: Database name
- `query`: SQL query or collection name
- `username`, `password`: Credentials

**Effects:** `Effect.IO | Effect.NETWORK`

**Example:**

```python
db_read = DatabaseRead("read_users", {
    "type": "postgresql",
    "host": "localhost",
    "database": "mydb",
    "query": "SELECT * FROM users"
})

users = db_read.execute(None)
```

---

### `quiver.connectors.DatabaseWrite`

Write to database.

**Constructor:**

```python
DatabaseWrite(
    name: str,
    config: dict  # Database configuration
)
```

**Config keys:**
- `type`: Database type
- `host`: Database host
- `database`: Database name
- `table`: Target table/collection
- `username`, `password`: Credentials

**Effects:** `Effect.IO | Effect.NETWORK`

**Example:**

```python
db_write = DatabaseWrite("write_users", {
    "type": "postgresql",
    "host": "localhost",
    "database": "mydb",
    "table": "users"
})

db_write.execute([{"name": "Alice", "email": "alice@example.com"}])
```

---

## Traced Module

### `quiver.traced.I`

Identity morphism.

**Constructor:**

```python
I(type: Optional[DataType] = None)
```

**Type Signature:** `A → A`

**Example:**

```python
from quiver.traced import I

identity = I()
result = identity.execute(42)  # 42
```

---

### `quiver.traced.TracedMorphism`

Create traced morphism for feedback loops.

**Constructor:**

```python
TracedMorphism(
    morphism: Morphism[A @ U, B @ U],
    name: Optional[str] = None
)
```

**Type Signature:**
- Input: `A @ U` (input ⊗ traced state)
- Output: `B @ U` (output ⊗ new state)
- After tracing: `A → B` (state is threaded automatically)

**Example:**

```python
# Morphism that increments both value and counter
step = Transform(
    "step",
    IntType @ IntType,  # (value, counter)
    IntType @ IntType,  # (new_value, new_counter)
    lambda pair: (pair[0] + 1, pair[1] + 1)
)

traced = TracedMorphism(step)
result = traced.execute((0, 0))  # (1, 1)
```

---

### `quiver.traced.ConversationState`

Immutable conversation state with monoidal structure.

**Constructor:**

```python
ConversationState(
    messages: list[Message] = [],
    max_length: int = 20,
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST,
    summarizer: Optional[Callable[[list[Message]], str]] = None,
    metadata: dict = {}
)
```

**Methods:**

```python
@staticmethod
def empty(
    max_length: int = 20,
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST,
    summarizer: Optional[Callable] = None
) -> ConversationState:
    """Create empty conversation (identity element)."""

def __matmul__(self, other: ConversationState) -> ConversationState:
    """Monoidal composition: concatenate and compact."""

def add_message(
    self,
    role: Role,
    content: str,
    metadata: Optional[dict] = None
) -> ConversationState:
    """Add message (returns new state)."""

def get_messages_for_llm(self) -> list[dict]:
    """Convert to LLM API format."""

def total_tokens(self) -> int:
    """Estimate total tokens."""
```

**Example:**

```python
from quiver.traced import ConversationState, Message, Role

# Create state
state = ConversationState([
    Message(Role.SYSTEM, "You are helpful"),
    Message(Role.USER, "Hello")
])

# Add message
new_state = state.add_message(Role.ASSISTANT, "Hi there!")

# Compose states
combined = state @ new_state
```

---

### `quiver.traced.Message`

Immutable conversation message.

**Constructor:**

```python
Message(
    role: Role,
    content: str,
    metadata: dict = {}
)
```

**Attributes:**
- `role: Role` - Message role (SYSTEM, USER, ASSISTANT, FUNCTION)
- `content: str` - Message content
- `metadata: dict` - Optional metadata

**Example:**

```python
from quiver.traced import Message, Role

msg = Message(Role.USER, "What is 2+2?")
print(msg.role)     # Role.USER
print(msg.content)  # "What is 2+2?"
```

---

### `quiver.traced.Role`

Message role enum.

**Values:**
- `Role.SYSTEM` - System message
- `Role.USER` - User message
- `Role.ASSISTANT` - Assistant message
- `Role.FUNCTION` - Function/tool call message

---

### `quiver.traced.CompactionStrategy`

Conversation history compaction strategy.

**Values:**
- `TRUNCATE_OLDEST` - Keep most recent messages
- `TRUNCATE_MIDDLE` - Keep system + recent messages
- `SLIDING_WINDOW` - Alias for TRUNCATE_OLDEST
- `SUMMARIZE_OLDEST` - Summarize old messages (requires summarizer)

---

### `quiver.traced.ConversationalAgent`

Agent with conversation memory.

**Constructor:**

```python
ConversationalAgent(
    name: str,
    llm: Morphism[str, str],
    system_prompt: Optional[str] = None,
    max_history: int = 20,
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST,
    summarizer: Optional[Callable] = None
)
```

**Methods:**

```python
def execute(self, query: str) -> str:
    """Execute agent (imperative - mutates internal state)."""

def chat_stateful(self, query: str) -> tuple[str, ConversationalAgent]:
    """Chat and return (response, new_agent) without mutation."""

def get_history(self) -> list[Message]:
    """Get conversation history."""

def get_history_summary(self) -> str:
    """Get formatted history summary."""

def reset(self) -> ConversationalAgent:
    """Create new agent with empty history."""
```

**Example:**

```python
from quiver.traced import ConversationalAgent
from quiver.connectors import OpenAIChat

llm = OpenAIChat(...)
agent = ConversationalAgent(
    name="assistant",
    llm=llm,
    system_prompt="You are helpful"
)

# Imperative style
response = agent.execute("Hello")

# Functional style
response, new_agent = agent.chat_stateful("Hello")
```

---

### `quiver.traced.create_conversational_agent`

Helper to create conversational agent.

**Function:**

```python
def create_conversational_agent(
    llm: Morphism[str, str],
    name: str = "agent",
    system_prompt: Optional[str] = None,
    max_history: int = 20,
    compaction_strategy: CompactionStrategy = CompactionStrategy.TRUNCATE_OLDEST,
    summarizer: Optional[Callable] = None
) -> ConversationalAgent:
    """Create conversational agent with specified configuration."""
```

**Example:**

```python
from quiver.traced import create_conversational_agent
from quiver.connectors import OpenAIChat

llm = OpenAIChat(...)
agent = create_conversational_agent(
    llm,
    system_prompt="You are a coding assistant",
    max_history=25
)
```

---

## Effects Module

### `quiver.effects.Effect`

Effect flags for morphisms.

**Values:**

```python
Effect.PURE         # No side effects
Effect.IO           # File I/O
Effect.NETWORK      # Network calls
Effect.RANDOM       # Non-deterministic
Effect.TIME         # Time-dependent
Effect.LOG          # Logging
```

**Operators:**

```python
# Combine effects
effects = Effect.IO | Effect.NETWORK

# Check if effect present
if Effect.RANDOM in effects:
    print("Non-deterministic!")
```

---

### `quiver.effects.cost.CostEstimate`

Base class for cost estimation.

**Methods:**

```python
def lower_bound(self) -> float:
    """Minimum cost."""

def upper_bound(self) -> float:
    """Maximum cost."""

def __add__(self, other: CostEstimate) -> CostEstimate:
    """Compose costs."""
```

---

### `quiver.effects.cost.DeterministicCost`

Fixed cost estimate.

**Constructor:**

```python
DeterministicCost(cost: float)
```

**Example:**

```python
from quiver.effects.cost import DeterministicCost

cost = DeterministicCost(0.002)  # $0.002
print(cost.lower_bound())  # 0.002
print(cost.upper_bound())  # 0.002
```

---

### `quiver.effects.cost.CostRange`

Uncertain cost estimate.

**Constructor:**

```python
CostRange(min: float, max: float)
```

**Example:**

```python
from quiver.effects.cost import CostRange

cost = CostRange(0.001, 0.005)  # $0.001 - $0.005
print(cost.lower_bound())  # 0.001
print(cost.upper_bound())  # 0.005

# Composition
cost2 = CostRange(0.002, 0.004)
total = cost + cost2
print(total.lower_bound())  # 0.003
print(total.upper_bound())  # 0.009
```

---

## Cache Module

### `quiver.cache.CacheBackend`

Abstract cache backend.

**Methods:**

```python
def get(self, key: str) -> Optional[Any]:
    """Get cached value."""

def set(self, key: str, value: Any, ttl: Optional[int] = None):
    """Set cached value with optional TTL."""

def delete(self, key: str):
    """Delete cached value."""

def clear(self):
    """Clear all cached values."""
```

---

### `quiver.cache.InMemoryCache`

In-memory cache backend.

**Constructor:**

```python
InMemoryCache(max_size: int = 1000)
```

**Example:**

```python
from quiver.cache import InMemoryCache

cache = InMemoryCache(max_size=5000)
cache.set("key", "value", ttl=3600)
value = cache.get("key")
```

---

### `quiver.cache.FileCache`

File-based cache backend (persistent).

**Constructor:**

```python
FileCache(cache_dir: str = "/tmp/quiver_cache")
```

**Example:**

```python
from quiver.cache import FileCache

cache = FileCache("/var/cache/quiver")
cache.set("key", "value")
value = cache.get("key")
```

---

### `quiver.cache.RedisCache`

Redis cache backend (distributed).

**Constructor:**

```python
RedisCache(
    host: str = "localhost",
    port: int = 6379,
    db: int = 0,
    password: Optional[str] = None
)
```

**Example:**

```python
from quiver.cache import RedisCache

cache = RedisCache(host="redis.example.com", port=6379)
cache.set("key", "value", ttl=7200)
value = cache.get("key")
```

---

## Optimizer Module

### `quiver.optimizer.Optimizer`

Query optimizer for morphism pipelines.

**Constructor:**

```python
Optimizer(config: OptimizerConfig = OptimizerConfig())
```

**Methods:**

```python
def optimize(self, morphism: Morphism) -> Morphism:
    """Optimize morphism pipeline."""
```

**Example:**

```python
from quiver.optimizer import Optimizer, OptimizerConfig

optimizer = Optimizer(OptimizerConfig(
    max_iterations=10,
    enable_fusion=True,
    enable_pushdown=True
))

optimized = optimizer.optimize(pipeline)
result = optimized.execute(data)
```

---

### `quiver.optimizer.OptimizerConfig`

Optimizer configuration.

**Constructor:**

```python
OptimizerConfig(
    max_iterations: int = 10,
    enable_fusion: bool = True,
    enable_pushdown: bool = True,
    custom_rules: list[RewriteRule] = []
)
```

---

### `quiver.optimizer.RewriteRule`

Custom optimization rule.

**Methods:**

```python
def can_apply(self, morphism: Morphism) -> bool:
    """Check if rule can be applied."""

def apply(self, morphism: Morphism) -> Morphism:
    """Apply rewrite rule."""
```

**Example:**

```python
from quiver.optimizer import RewriteRule

class MyRule(RewriteRule):
    def can_apply(self, morphism):
        # Check if applicable
        return isinstance(morphism, SomeMorphismType)

    def apply(self, morphism):
        # Return optimized version
        return optimized_morphism

optimizer = Optimizer(OptimizerConfig(
    custom_rules=[MyRule()]
))
```

---

This reference covers the complete Quiver API. For usage examples, see `examples.md`. For conceptual guidance, see `SKILL.md`.
