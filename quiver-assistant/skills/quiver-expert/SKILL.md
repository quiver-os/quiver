# Quiver Expert Skill

This skill provides comprehensive knowledge of the Quiver functional data pipeline framework with categorical foundations.

## Table of Contents

1. [Core Concepts](#core-concepts)
2. [Type System](#type-system)
3. [Morphisms](#morphisms)
4. [Composition Operators](#composition-operators)
5. [Effect Tracking](#effect-tracking)
6. [Available Morphisms](#available-morphisms)
7. [LLM Integration](#llm-integration)
8. [Caching](#caching)
9. [Optimization](#optimization)
10. [Common Patterns](#common-patterns)
11. [Code Generation Templates](#code-generation-templates)

---

## Core Concepts

### What is Quiver?

Quiver is a functional data pipeline framework built on category theory. Every operation is a **morphism** (function between typed objects) that composes cleanly with other morphisms.

**Key Principles:**
- **Pure composition**: Morphisms compose via `>>` (sequential) and `@` (parallel)
- **Effect tracking**: Every morphism declares its side effects
- **Type safety**: Strong typing with `DataType[T]`
- **Purity guarantees**: Deterministic morphisms can be cached safely
- **Cost awareness**: LLM operations estimate token costs

### Category Theory Foundations

- **Morphism**: A function `f: A → B` with source type A and target type B
- **Composition**: `f >> g` creates `A → C` when `f: A → B` and `g: B → C`
- **Identity**: `I()` is the identity morphism (does nothing)
- **Associativity**: `(f >> g) >> h == f >> (g >> h)`
- **Monoidal Product**: `f @ g` runs morphisms in parallel on product types

---

## Type System

### DataType

All Quiver morphisms are typed:

```python
from quiver.core.types import DataType

# Built-in types
IntType = DataType("Int", int)
StrType = DataType("Str", str)
FloatType = DataType("Float", float)
BoolType = DataType("Bool", bool)

# Custom types
PersonType = DataType("Person", Person)
DataFrameType = DataType("DataFrame", pd.DataFrame)

# Product types (for parallel composition)
PairType = IntType @ StrType  # Pair of (int, str)
```

### Type Checking

Quiver enforces type safety at composition time:

```python
f = Transform("f", IntType, StrType, lambda x: str(x))
g = Transform("g", StrType, FloatType, lambda x: float(x))

# ✓ Valid: types align
pipeline = f >> g  # Int → Str → Float

# ✗ Invalid: type mismatch
h = Transform("h", BoolType, IntType, lambda x: 1 if x else 0)
bad = f >> h  # Error! Str → Float can't compose with Bool → Int
```

---

## Morphisms

### Base Class

All morphisms inherit from `Morphism[S, T]`:

```python
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects import Effect

class MyMorphism(Morphism[int, str]):
    effects = Effect.PURE  # Declare effects

    def __init__(self, name: str):
        super().__init__(name, DataType("Int", int), DataType("Str", str))

    def execute_impl(self, data: int) -> str:
        """Actual transformation logic."""
        return str(data)
```

### Key Properties

- `source_type: DataType[S]` - Input type
- `target_type: DataType[T]` - Output type
- `effects: Effect` - Side effects (PURE, IO, NETWORK, etc.)
- `is_deterministic: bool` - True if Effect.RANDOM not present
- `execute(data: S) -> T` - Run the morphism

---

## Composition Operators

### Sequential Composition: `>>`

Compose morphisms in sequence:

```python
f = Transform("double", IntType, IntType, lambda x: x * 2)
g = Transform("to_str", IntType, StrType, lambda x: str(x))

pipeline = f >> g  # Int → Int → Str
result = pipeline.execute(5)  # "10"
```

**Laws:**
- Associativity: `(f >> g) >> h == f >> (g >> h)`
- Identity: `f >> I() == I() >> f == f`

### Parallel Composition: `@`

Compose morphisms in parallel (monoidal product):

```python
f = Transform("double", IntType, IntType, lambda x: x * 2)
g = Transform("upper", StrType, StrType, lambda s: s.upper())

parallel = f @ g  # (Int @ Str) → (Int @ Str)
result = parallel.execute((5, "hello"))  # (10, "HELLO")
```

### Branching: `&&&`

Fan input to two morphisms:

```python
f = Transform("double", IntType, IntType, lambda x: x * 2)
g = Transform("triple", IntType, IntType, lambda x: x * 3)

branch = f &&& g  # Int → (Int @ Int)
result = branch.execute(5)  # (10, 15)
```

### Choice: `|||`

Choose between two morphisms based on Either type:

```python
left = Transform("add_one", IntType, IntType, lambda x: x + 1)
right = Transform("len", StrType, IntType, lambda s: len(s))

choice = left ||| right  # (Int + Str) → Int
result1 = choice.execute(Left(5))  # 6
result2 = choice.execute(Right("hello"))  # 5
```

---

## Effect Tracking

Every morphism declares its effects:

```python
from quiver.effects import Effect

# Pure (no side effects)
effects = Effect.PURE

# File I/O
effects = Effect.IO

# Network calls
effects = Effect.NETWORK

# Random/non-deterministic
effects = Effect.RANDOM

# Time-dependent
effects = Effect.TIME

# Logging
effects = Effect.LOG

# Combined
effects = Effect.IO | Effect.NETWORK
effects = Effect.NETWORK | Effect.RANDOM | Effect.TIME  # LLM call
```

### Effect Composition

Effects compose through union:

```python
f.effects = Effect.IO
g.effects = Effect.NETWORK

(f >> g).effects == Effect.IO | Effect.NETWORK  # ✓
```

### Purity and Caching

Only **pure** or **deterministic** morphisms can be cached:

```python
# ✓ Cacheable (deterministic)
f = Transform("double", IntType, IntType, lambda x: x * 2)
assert f.is_deterministic  # True (no Effect.RANDOM)

# ✗ Not cacheable (non-deterministic)
from quiver.connectors import OpenAIChat
llm = OpenAIChat(..., temperature=0.7)  # Non-zero temperature
assert not llm.is_deterministic  # False
```

---

## Available Morphisms

### 1. Transform

General-purpose transformation:

```python
from quiver.morphisms import Transform

double = Transform(
    name="double",
    source=IntType,
    target=IntType,
    func=lambda x: x * 2,
    effects=Effect.PURE
)
```

### 2. Map

Apply morphism to each element of a collection:

```python
from quiver.morphisms import Map

double = Transform("double", IntType, IntType, lambda x: x * 2)
map_double = Map(double)  # List[Int] → List[Int]

result = map_double.execute([1, 2, 3])  # [2, 4, 6]
```

### 3. Filter

Filter collection based on predicate:

```python
from quiver.morphisms import Filter

is_even = lambda x: x % 2 == 0
filter_even = Filter(IntType, is_even)

result = filter_even.execute([1, 2, 3, 4])  # [2, 4]
```

### 4. Reduce

Reduce collection to single value:

```python
from quiver.morphisms import Reduce

sum_ints = Reduce(IntType, IntType, lambda acc, x: acc + x, initial=0)

result = sum_ints.execute([1, 2, 3, 4])  # 10
```

### 5. ParallelMap

Map morphism in parallel (for independent operations):

```python
from quiver.morphisms import ParallelMap

expensive = Transform("expensive", IntType, IntType, slow_function)
parallel_expensive = ParallelMap(expensive, max_workers=4)

result = parallel_expensive.execute([1, 2, 3, 4])  # Runs in parallel
```

### 6. APICall

Make HTTP requests:

```python
from quiver.connectors import APICall

get_user = APICall(
    name="get_user",
    url="https://api.example.com/users/{id}",
    method="GET",
    response_type=UserType
)

user = get_user.execute({"id": 123})
```

### 7. ReadFile / WriteFile

File I/O operations:

```python
from quiver.morphisms import ReadFile, WriteFile

read = ReadFile("data.csv")
write = WriteFile("output.csv")

# Pipeline
pipeline = read >> transform >> write
```

### 8. Cached

Wrap morphism with caching:

```python
from quiver.morphisms import CachedMorphism
from quiver.cache import InMemoryCache

cache = InMemoryCache()
expensive = Transform("expensive", IntType, IntType, expensive_func)

# Only works if morphism is deterministic!
cached = CachedMorphism(expensive, cache, ttl=3600)

result1 = cached.execute(5)  # Computed
result2 = cached.execute(5)  # From cache
```

### 9. I (Identity)

Identity morphism (does nothing):

```python
from quiver.traced import I

identity = I()  # A → A for any type A
result = identity.execute(42)  # 42
```

---

## LLM Integration

### OpenAI Chat

```python
from quiver.connectors import OpenAIChat
from quiver.effects import Effect
import os

llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.7,  # Non-zero = non-deterministic
    max_tokens=1000
)

# Effects are automatically set
assert llm.effects == (Effect.NETWORK | Effect.RANDOM | Effect.TIME)
assert not llm.is_deterministic  # temperature > 0
```

### Deterministic LLM (temperature=0)

```python
deterministic_llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="gpt-4",
    temperature=0.0  # Deterministic!
)

assert deterministic_llm.is_deterministic  # True
# Can be cached safely
```

### Cost Estimation

LLM operations have uncertain costs:

```python
from quiver.effects.cost import CostRange

# LLMs return CostRange
cost = llm.estimate_cost("Classify this text: ...")
print(f"Estimated cost: ${cost.lower_bound():.4f} - ${cost.upper_bound():.4f}")

# Compose costs
pipeline = read >> llm >> save
total_cost = pipeline.estimate_cost(input_data)
```

### Conversational Agents

Use traced morphisms for agents with memory:

```python
from quiver.traced import create_conversational_agent, CompactionStrategy

agent = create_conversational_agent(
    llm,
    system_prompt="You are a helpful coding assistant",
    max_history=20,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Chat - history is automatic!
response1 = agent.execute("How do I reverse a list in Python?")
response2 = agent.execute("Can you show an example?")  # Remembers context!
```

---

## Caching

### When to Cache

Cache morphisms that are:
- **Deterministic** (`is_deterministic == True`)
- **Expensive** (slow computations, API calls)
- **Reused** (same inputs occur multiple times)

### Cache Backends

```python
from quiver.cache import InMemoryCache, FileCache, RedisCache

# In-memory (fast, not persistent)
cache = InMemoryCache(max_size=1000)

# File-based (persistent)
cache = FileCache("/tmp/quiver_cache")

# Redis (distributed)
cache = RedisCache(host="localhost", port=6379)
```

### Using Cached Morphisms

```python
from quiver.morphisms import CachedMorphism

expensive = Transform("expensive", IntType, StrType, expensive_func)

# Wrap with cache
cached = CachedMorphism(
    inner=expensive,
    cache=InMemoryCache(),
    ttl=3600  # 1 hour
)

# First call: computed
result1 = cached.execute(42)

# Second call: from cache
result2 = cached.execute(42)  # Fast!
```

### Safety

`CachedMorphism` prevents caching non-deterministic morphisms:

```python
from quiver.connectors import OpenAIChat

llm = OpenAIChat(..., temperature=0.7)  # Non-deterministic

# ✗ Error! Cannot cache non-deterministic morphism
cached_llm = CachedMorphism(llm, cache)
# ValueError: Cannot cache non-deterministic morphism 'openai_chat'
```

---

## Optimization

### Query Optimizer

Quiver has a query optimizer that applies rewrite rules:

```python
from quiver.optimizer import Optimizer, OptimizerConfig

optimizer = Optimizer(config=OptimizerConfig(
    max_iterations=10,
    enable_fusion=True,
    enable_pushdown=True
))

# Optimize pipeline
optimized = optimizer.optimize(pipeline)
result = optimized.execute(data)
```

### Common Optimizations

**Map Fusion:**
```python
# Before
f = Map(Transform("f", IntType, IntType, lambda x: x * 2))
g = Map(Transform("g", IntType, IntType, lambda x: x + 1))
pipeline = f >> g  # Two passes

# After optimization
pipeline = Map(Transform("fused", IntType, IntType, lambda x: (x * 2) + 1))  # One pass
```

**Filter Pushdown:**
```python
# Before
pipeline = expensive_read >> expensive_transform >> filter

# After optimization
pipeline = expensive_read >> filter >> expensive_transform  # Process less data
```

### Custom Optimization Rules

```python
from quiver.optimizer import RewriteRule

class MyRule(RewriteRule):
    def can_apply(self, morphism: Morphism) -> bool:
        # Check if rule applies
        pass

    def apply(self, morphism: Morphism) -> Morphism:
        # Return optimized morphism
        pass

optimizer = Optimizer(config=OptimizerConfig(
    custom_rules=[MyRule()]
))
```

---

## Common Patterns

### Pattern 1: ETL Pipeline

```python
from quiver.morphisms import ReadFile, WriteFile, Transform, Filter

# Extract
extract = ReadFile("data.csv", format="csv")

# Transform
clean = Transform("clean", DataFrameType, DataFrameType, clean_data)
enrich = Transform("enrich", DataFrameType, DataFrameType, enrich_data)

# Load
load = WriteFile("output.csv", format="csv")

# Compose
etl_pipeline = extract >> clean >> enrich >> load
etl_pipeline.execute(None)
```

### Pattern 2: LLM Classification

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Map, CachedMorphism

# Create LLM
llm = OpenAIChat(api_key=..., model="gpt-4", temperature=0.0)

# Prompt template
classify_prompt = Transform(
    "classify_prompt",
    StrType,
    StrType,
    lambda text: f"Classify sentiment (positive/negative/neutral): {text}"
)

# Classification morphism
classifier = classify_prompt >> llm

# Cache it (deterministic!)
cached_classifier = CachedMorphism(classifier, cache=InMemoryCache())

# Map over collection
batch_classifier = Map(cached_classifier)

# Execute
reviews = ["Great product!", "Terrible service", "It's okay"]
sentiments = batch_classifier.execute(reviews)
```

### Pattern 3: Parallel API Calls

```python
from quiver.connectors import APICall
from quiver.morphisms import ParallelMap

# API endpoint
get_user = APICall(
    name="get_user",
    url="https://api.example.com/users/{id}",
    method="GET"
)

# Parallel fetcher
parallel_fetch = ParallelMap(get_user, max_workers=10)

# Execute
user_ids = [1, 2, 3, 4, 5]
users = parallel_fetch.execute(user_ids)  # Fetches in parallel
```

### Pattern 4: Multi-Step AI Pipeline

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Transform, CachedMorphism

# Step 1: Extract key points
extract_llm = OpenAIChat(model="gpt-4", temperature=0.0)
extract_prompt = Transform("extract", StrType, StrType,
    lambda doc: f"Extract key points from: {doc}")
extract = extract_prompt >> extract_llm

# Step 2: Summarize
summarize_llm = OpenAIChat(model="gpt-4", temperature=0.0)
summarize_prompt = Transform("summarize", StrType, StrType,
    lambda points: f"Summarize these points: {points}")
summarize = summarize_prompt >> summarize_llm

# Step 3: Generate action items
action_llm = OpenAIChat(model="gpt-4", temperature=0.3)
action_prompt = Transform("actions", StrType, StrType,
    lambda summary: f"Generate action items from: {summary}")
generate_actions = action_prompt >> action_llm

# Compose pipeline
pipeline = extract >> summarize >> generate_actions

# Execute
document = "Long meeting transcript..."
action_items = pipeline.execute(document)
```

### Pattern 5: Conversational Agent with Memory

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent, CompactionStrategy

# Create LLM
llm = OpenAIChat(model="gpt-4", temperature=0.7)

# Create agent with conversation memory
agent = create_conversational_agent(
    llm,
    system_prompt="You are a helpful data analyst",
    max_history=25,
    compaction_strategy=CompactionStrategy.TRUNCATE_MIDDLE
)

# Multi-turn conversation
agent.execute("I have a CSV with sales data")
agent.execute("Can you suggest how to analyze it?")
agent.execute("Show me Python code for that")
agent.execute("What about handling missing values?")  # Remembers context!

# Check history
print(agent.get_history_summary())
```

---

## Code Generation Templates

### Template 1: Basic Pipeline

```python
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.morphisms import Transform
from quiver.effects import Effect

# Define types
InputType = DataType("Input", <input_class>)
OutputType = DataType("Output", <output_class>)

# Define transformations
step1 = Transform(
    name="<step_name>",
    source=InputType,
    target=OutputType,
    func=lambda x: <transformation>,
    effects=Effect.<PURE|IO|NETWORK|etc>
)

# Compose pipeline
pipeline = step1 >> step2 >> step3

# Execute
result = pipeline.execute(<input_data>)
```

### Template 2: LLM-Powered Pipeline

```python
from quiver.connectors import OpenAIChat
from quiver.morphisms import Transform, Map
from quiver.effects.cost import CostRange
import os

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="<model_name>",
    temperature=<0.0_for_deterministic_or_higher>,
    max_tokens=<max_tokens>
)

# Create prompt template
prompt = Transform(
    name="<prompt_name>",
    source=<SourceType>,
    target=StrType,
    func=lambda x: f"<prompt_template>",
    effects=Effect.PURE
)

# Compose
llm_pipeline = prompt >> llm

# For batch processing
batch_pipeline = Map(llm_pipeline)

# Execute
result = llm_pipeline.execute(<input>)

# Estimate cost
cost = llm_pipeline.estimate_cost(<input>)
print(f"Cost: ${cost.lower_bound():.4f} - ${cost.upper_bound():.4f}")
```

### Template 3: Cached Expensive Operation

```python
from quiver.morphisms import Transform, CachedMorphism
from quiver.cache import InMemoryCache
from quiver.effects import Effect

# Define expensive operation
expensive_op = Transform(
    name="<op_name>",
    source=<SourceType>,
    target=<TargetType>,
    func=<expensive_function>,
    effects=Effect.NETWORK  # Must not have Effect.RANDOM!
)

# Add caching
cache = InMemoryCache(max_size=1000)
cached_op = CachedMorphism(
    inner=expensive_op,
    cache=cache,
    ttl=3600  # 1 hour
)

# Use in pipeline
pipeline = step1 >> cached_op >> step2

# Execute
result = pipeline.execute(<input>)
```

### Template 4: Conversational Agent

```python
from quiver.connectors import OpenAIChat
from quiver.traced import create_conversational_agent, CompactionStrategy
import os

# Create LLM
llm = OpenAIChat(
    api_key=os.getenv("OPENAI_API_KEY"),
    model="<model>",
    temperature=<temp>
)

# Create conversational agent
agent = create_conversational_agent(
    llm,
    name="<agent_name>",
    system_prompt="<system_instructions>",
    max_history=<max_messages>,
    compaction_strategy=CompactionStrategy.<TRUNCATE_OLDEST|TRUNCATE_MIDDLE|SUMMARIZE_OLDEST>
)

# Chat (imperative style)
response = agent.execute("<user_query>")

# OR functional style (immutable)
response, new_agent = agent.chat_stateful("<user_query>")

# Get history
history = agent.get_history()
summary = agent.get_history_summary()

# Reset conversation
fresh_agent = agent.reset()
```

### Template 5: Parallel Processing

```python
from quiver.morphisms import Transform, ParallelMap, Map
from quiver.effects import Effect

# Define operation to parallelize
operation = Transform(
    name="<operation_name>",
    source=<ItemType>,
    target=<ResultType>,
    func=<operation_func>,
    effects=Effect.<NETWORK|IO|etc>
)

# Create parallel version
parallel_operation = ParallelMap(
    morphism=operation,
    max_workers=<num_workers>  # Adjust based on workload
)

# Execute on collection
items = [<item1>, <item2>, <item3>, ...]
results = parallel_operation.execute(items)
```

---

## Best Practices

### 1. Type Everything

Always use explicit types for clarity and safety:

```python
# ✓ Good
IntType = DataType("Int", int)
transform = Transform("double", IntType, IntType, lambda x: x * 2)

# ✗ Avoid
transform = Transform("double", ..., ..., lambda x: x * 2)  # Unclear types
```

### 2. Declare Effects Accurately

Be honest about side effects:

```python
# ✓ Good
effects = Effect.NETWORK | Effect.TIME  # API call with timestamp

# ✗ Bad
effects = Effect.PURE  # Lying! This breaks caching assumptions
```

### 3. Use Caching Wisely

Only cache deterministic operations:

```python
# ✓ Good
llm = OpenAIChat(temperature=0.0)  # Deterministic
cached = CachedMorphism(llm, cache)

# ✗ Bad
llm = OpenAIChat(temperature=0.7)  # Non-deterministic
cached = CachedMorphism(llm, cache)  # Will raise ValueError
```

### 4. Compose Small Morphisms

Build pipelines from small, reusable pieces:

```python
# ✓ Good
clean = Transform("clean", DataFrameType, DataFrameType, clean_func)
filter_valid = Filter(DataFrameType, is_valid)
enrich = Transform("enrich", DataFrameType, DataFrameType, enrich_func)
pipeline = clean >> filter_valid >> enrich

# ✗ Avoid
monolith = Transform("everything", DataFrameType, DataFrameType,
    lambda df: enrich_func(filter_valid(clean_func(df))))
```

### 5. Use Traced Morphisms for State

Don't manage state manually - use traced morphisms:

```python
# ✓ Good - automatic state threading
agent = create_conversational_agent(llm, max_history=20)
agent.execute("Hello")
agent.execute("How are you?")  # Remembers previous exchange

# ✗ Bad - manual state management
conversation_history = []
def chat(query):
    conversation_history.append({"role": "user", "content": query})
    response = llm.execute(conversation_history)
    conversation_history.append({"role": "assistant", "content": response})
    return response
```

---

## Quick Reference

### Import Guide

```python
# Core
from quiver.core.morphism import Morphism
from quiver.core.types import DataType
from quiver.effects import Effect

# Basic morphisms
from quiver.morphisms import Transform, Map, Filter, Reduce, ParallelMap

# File I/O
from quiver.morphisms import ReadFile, WriteFile

# Caching
from quiver.morphisms import CachedMorphism
from quiver.cache import InMemoryCache, FileCache, RedisCache

# LLM connectors
from quiver.connectors import OpenAIChat, APICall

# Traced morphisms (conversational agents)
from quiver.traced import (
    ConversationalAgent,
    create_conversational_agent,
    CompactionStrategy,
    ConversationState,
    Message,
    Role,
    I  # Identity morphism
)

# Cost estimation
from quiver.effects.cost import CostEstimate, CostRange, DeterministicCost

# Optimization
from quiver.optimizer import Optimizer, OptimizerConfig
```

### Common Type Definitions

```python
from quiver.core.types import DataType
import pandas as pd

StrType = DataType("Str", str)
IntType = DataType("Int", int)
FloatType = DataType("Float", float)
BoolType = DataType("Bool", bool)
ListIntType = DataType("List[Int]", list[int])
DataFrameType = DataType("DataFrame", pd.DataFrame)
DictType = DataType("Dict", dict)
```

### Effect Combinations

```python
from quiver.effects import Effect

# Pure computation
Effect.PURE

# File operations
Effect.IO

# API calls (deterministic)
Effect.NETWORK

# LLM calls (non-deterministic)
Effect.NETWORK | Effect.RANDOM | Effect.TIME

# Database operations
Effect.IO | Effect.NETWORK

# Logging
Effect.LOG

# Time-dependent
Effect.TIME
```

---

This skill provides the foundation for building production-quality Quiver pipelines. Reference the `examples.md` and `api-reference.md` files for additional patterns and detailed API documentation.
