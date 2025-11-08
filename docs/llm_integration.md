# LLM Integration Guide

This guide explains how to integrate Large Language Model (LLM) calls into Quiver pipelines safely and effectively, with proper handling of non-determinism, uncertain costs, and caching.

## Table of Contents

- [Overview](#overview)
- [Non-Determinism and Caching](#non-determinism-and-caching)
- [Cost Tracking with Uncertainty](#cost-tracking-with-uncertainty)
- [Effect Tracking](#effect-tracking)
- [Best Practices](#best-practices)
- [Examples](#examples)

## Overview

LLM calls present unique challenges for categorical composition:

1. **Non-determinism**: Same input can produce different outputs (due to sampling)
2. **Uncertain costs**: Token usage varies based on response length
3. **Multiple effects**: Network calls, time dependency, randomness

Quiver handles these challenges through:
- `is_deterministic` flag (prevents unsafe caching)
- `CostRange` class (tracks min/max cost bounds)
- Effect tracking (`Effect.NETWORK | Effect.RANDOM | Effect.TIME`)

## Non-Determinism and Caching

### The Problem

LLM calls with sampling (temperature > 0) are **non-deterministic**:

```python
llm = OpenAIChat(..., temperature=0.7)
result1 = llm.execute("Summarize this")  # "The text discusses..."
result2 = llm.execute("Summarize this")  # "This passage explains..."
# ^ Different results for same input!
```

Caching such morphisms would **suppress non-determinism** and produce incorrect results.

### The Solution: `is_deterministic` Flag

Quiver tracks determinism via the `is_deterministic` property:

```python
from quiver.connectors import OpenAIChat
from quiver.effects import Effect

# Non-deterministic (temperature > 0)
llm_sample = OpenAIChat(..., temperature=0.7)
print(llm_sample.is_deterministic)  # False
print(Effect.RANDOM in llm_sample.effects)  # True

# Deterministic (temperature = 0)
llm_det = OpenAIChat(..., temperature=0.0)
print(llm_det.is_deterministic)  # True (overridden despite RANDOM effect)
```

### Caching Safety

The `CachedMorphism` wrapper automatically checks determinism:

```python
from quiver.cache import InMemoryCache
from quiver.morphisms import with_cache

cache = InMemoryCache()

# ✓ Safe - deterministic
llm_det = OpenAIChat(..., temperature=0.0)
cached_llm = with_cache(llm_det, cache)

# ✗ ERROR - non-deterministic
llm_sample = OpenAIChat(..., temperature=0.7)
cached_llm = with_cache(llm_sample, cache)
# ValueError: Cannot cache non-deterministic morphism
```

### When to Cache LLM Calls

| Scenario | Cache? | Why |
|----------|--------|-----|
| `temperature=0` | ✓ Yes | Deterministic output |
| `temperature>0` | ✗ No | Non-deterministic sampling |
| Embeddings | ✓ Yes | Always deterministic |
| Classification with fixed labels | ✓ Yes (if temp=0) | Predictable output |
| Creative writing | ✗ No | Intentionally random |

## Cost Tracking with Uncertainty

### The Problem

LLM costs depend on **response token count**, which is unknown until generation:

```python
llm.execute("Hi")
# Cost: $0.05 (short response)

llm.execute("Explain quantum mechanics in detail")
# Cost: $2.50 (long response)
```

Fixed cost estimates don't capture this uncertainty.

### The Solution: `CostRange`

Track costs as ranges with min/max bounds:

```python
from quiver.effects import CostRange, DeterministicCost

# Deterministic cost (pure transform)
transform.cost = DeterministicCost(0.001)

# Uncertain cost (LLM call)
llm.cost = CostRange(min=0.10, max=5.00)

# Costs compose via monoid addition
total = transform.cost + llm.cost
# CostRange(min=0.101, max=5.001)

print(f"Will cost between ${total.lower_bound()} and ${total.upper_bound()}")
```

### Cost Composition

Costs form a **monoid**, so they compose cleanly:

```python
# Sequential composition (>>)
pipeline = fetch >> clean >> llm >> store
pipeline_cost = (
    fetch.cost +      # DeterministicCost(0.5)
    clean.cost +      # DeterministicCost(0.1)
    llm.cost +        # CostRange(0.1, 5.0)
    store.cost        # DeterministicCost(0.2)
)
# Result: CostRange(min=0.9, max=5.8)

# Batch processing (multiply by batch size)
batch_cost = llm.cost * 100
# CostRange(min=10.0, max=500.0)
```

### Practical Cost Estimation

```python
from quiver.connectors import OpenAIChat
from quiver.effects import CostRange

# Estimate based on model pricing and typical usage
llm = OpenAIChat(
    api_key="...",
    model="gpt-4",
    cost=CostRange(
        min=0.10,   # Short response (~100 tokens @ $0.001/token)
        max=10.00   # Long response (~10k tokens)
    )
)

# For better estimates, use historical data:
# - Track actual costs over time
# - Use percentiles (p50, p95) for min/max
# - Adjust based on prompt complexity
```

## Effect Tracking

LLM calls have multiple effects that must be tracked:

### Effect Classification

```python
from quiver.effects import Effect, LLM_CALL

# LLM calls have three effects:
LLM_CALL = Effect.NETWORK | Effect.RANDOM | Effect.TIME
```

| Effect | Meaning | Implications |
|--------|---------|-------------|
| `NETWORK` | Makes API call | Can fail, has latency |
| `RANDOM` | Non-deterministic | Can't cache (unless temp=0) |
| `TIME` | Time-dependent | Rate limits, variable latency |

### Special Case: Embeddings

Embeddings are **deterministic** despite being API calls:

```python
from quiver.connectors import OpenAIEmbedding
from quiver.effects import Effect

embed = OpenAIEmbedding(...)

# Effects: NETWORK | TIME (no RANDOM!)
print(embed.effects)  # Effect(NETWORK | TIME)
print(embed.is_deterministic)  # True

# Can safely cache embeddings
cached_embed = with_cache(embed, cache)  # ✓ OK
```

### Effect Propagation

Effects propagate through composition:

```python
# Pure transform
clean.effects == Effect.PURE

# LLM call
llm.effects == Effect.NETWORK | Effect.RANDOM | Effect.TIME

# Composed pipeline inherits all effects
pipeline = clean >> llm
pipeline.effects == Effect.NETWORK | Effect.RANDOM | Effect.TIME
```

## Best Practices

### 1. Always Set Temperature Explicitly

```python
# ✗ Bad - implicit default
llm = OpenAIChat(api_key="...", ...)

# ✓ Good - explicit temperature
llm = OpenAIChat(api_key="...", temperature=0.7, ...)
```

### 2. Use temperature=0 for Cacheable Operations

```python
# Classification, extraction, structured output
classifier = OpenAIChat(
    ...,
    temperature=0.0,  # Deterministic
    system_prompt="Classify sentiment as positive/negative/neutral"
)

# Can safely cache
cached_classifier = with_cache(classifier, cache)
```

### 3. Provide Cost Estimates

```python
from quiver.effects import CostRange

llm = OpenAIChat(
    ...,
    cost=CostRange(min=0.10, max=5.00),  # Explicit bounds
    latency=2000.0  # ~2 seconds expected
)
```

### 4. Handle Non-Determinism Appropriately

```python
# For creative tasks, embrace non-determinism
creative_llm = OpenAIChat(..., temperature=0.9)

# Don't cache - generate fresh each time
result = creative_llm.execute(prompt)

# For consistency needs, use temperature=0
consistent_llm = OpenAIChat(..., temperature=0.0)
cached_llm = with_cache(consistent_llm, cache)
```

### 5. Check Determinism in Stats

```python
stats = llm.stats()
print(f"Deterministic: {stats['is_deterministic']}")
print(f"Effects: {stats['effects']}")
print(f"Cost: ${stats['cost']}")
```

## Examples

### Example 1: Text Classification Pipeline

```python
from quiver import DataType
from quiver.connectors import OpenAIChat
from quiver.effects import CostRange
from quiver.cache import InMemoryCache
from quiver.morphisms import Transform, with_cache

# Types
RawText = DataType("RawText", str)
CleanText = DataType("CleanText", str)
Sentiment = DataType("Sentiment", str)

# Pure transform (deterministic)
clean = Transform("clean", RawText, CleanText)

# LLM classifier (deterministic with temp=0)
classify = OpenAIChat(
    name="classify_sentiment",
    api_key=os.getenv("OPENAI_API_KEY"),
    prompt_template="Classify sentiment: {text}\\nReturn only: positive, negative, or neutral",
    dom=CleanText,
    cod=Sentiment,
    model="gpt-4",
    temperature=0.0,  # Deterministic!
    cost=CostRange(min=0.05, max=0.50)
)

# Cache the classifier (safe - deterministic)
cache = InMemoryCache()
cached_classify = with_cache(classify, cache, ttl=3600)

# Compose pipeline
pipeline = clean >> cached_classify

# Execute
result = pipeline.execute("This product is amazing!")
# Subsequent calls with same input hit cache
```

### Example 2: RAG Pipeline with Mixed Determinism

```python
from quiver.connectors import OpenAIChat, OpenAIEmbedding

# Embedding (deterministic - always cacheable)
embed = OpenAIEmbedding(
    name="embed",
    api_key=api_key,
    dom=Text,
    cod=Vector
)

# Retrieval (deterministic - same query → same results)
retrieve = VectorSearch(
    name="retrieve",
    dom=Vector,
    cod=Documents
)

# Generation (non-deterministic - creative responses)
generate = OpenAIChat(
    name="generate",
    api_key=api_key,
    prompt_template="Answer based on: {docs}\\nQuestion: {query}",
    dom=Documents,
    cod=Answer,
    temperature=0.7  # Non-deterministic!
)

# Cache what we can
cached_embed = with_cache(embed, cache)
cached_retrieve = with_cache(retrieve, cache)
# Don't cache generate - it's non-deterministic

# RAG pipeline
rag = cached_embed >> cached_retrieve >> generate
```

### Example 3: Batch Processing with Cost Estimation

```python
from quiver.morphisms import Batch
from quiver.effects import CostRange

# LLM for processing individual items
process_item = OpenAIChat(
    ...,
    temperature=0.0,  # Deterministic for consistency
    cost=CostRange(min=0.10, max=2.00)
)

# Batch wrapper
process_batch = Batch(process_item, parallel=False)

# Estimate batch cost
batch_size = 100
estimated_cost = process_item.cost * batch_size
# CostRange(min=10.0, max=200.0)

print(f"Processing {batch_size} items")
print(f"Estimated cost: ${estimated_cost.lower_bound()} - ${estimated_cost.upper_bound()}")

# Execute batch
results = process_batch.execute(items)
```

### Example 4: Multi-Stage LLM Pipeline

```python
# Stage 1: Extract entities (deterministic)
extract = OpenAIChat(
    name="extract_entities",
    ...,
    temperature=0.0,
    cost=CostRange(min=0.20, max=1.50)
)

# Stage 2: Classify (deterministic)
classify = OpenAIChat(
    name="classify_entities",
    ...,
    temperature=0.0,
    cost=CostRange(min=0.10, max=0.80)
)

# Stage 3: Generate summary (creative)
summarize = OpenAIChat(
    name="generate_summary",
    ...,
    temperature=0.8,  # Non-deterministic
    cost=CostRange(min=0.50, max=5.00)
)

# Cache deterministic stages
cached_extract = with_cache(extract, cache)
cached_classify = with_cache(classify, cache)

# Full pipeline
pipeline = cached_extract >> cached_classify >> summarize

# Total cost estimate
total_cost = extract.cost + classify.cost + summarize.cost
# CostRange(min=0.80, max=7.30)
```

## Category Theory Perspective

### Morphisms in the Kleisli Category

LLM calls are morphisms in the **Kleisli category of the IO monad**:

```python
llm: Morphism[Prompt, Response]

# Building IO action (pure)
action = llm.execute_io(prompt)  # IO[Response]

# Executing action (impure)
result = action.run()  # Response
```

**Categorical laws hold structurally** (at the IO action level), not observationally (at the execution level):

```python
# Associativity at IO level (holds)
io1 = (f >> g) >> h
io2 = f >> (g >> h)
# io1 and io2 describe the same computation

# Observational equality (may fail due to randomness)
result1 = io1.run()
result2 = io2.run()
# result1 != result2 (different LLM samples)
```

### Costs as a Monoid

`CostRange` forms a monoid:

- **Identity**: `CostRange(0, 0)` (zero cost)
- **Associativity**: `(a + b) + c = a + (b + c)`
- **Commutativity**: `a + b = b + a`

This preserves traced monoidal category structure even with uncertain costs.

## Troubleshooting

### Error: "Cannot cache non-deterministic morphism"

**Cause**: Trying to cache an LLM with `temperature > 0`

**Solution**:
```python
# Option 1: Set temperature=0
llm = OpenAIChat(..., temperature=0.0)
cached = with_cache(llm, cache)  # ✓ OK

# Option 2: Don't cache
llm = OpenAIChat(..., temperature=0.7)
# Use directly without caching
```

### Cost Estimates Too Pessimistic

**Cause**: `CostRange` compounds worst-case bounds

**Solution**: Refine estimates based on historical data
```python
# Track actual costs
actual_costs = [llm.execute(prompt) for prompt in test_set]
min_cost = min(actual_costs)
max_cost = max(actual_costs)

llm.cost = CostRange(min=min_cost, max=max_cost)
```

### Unexpected Non-Determinism

**Check effects**:
```python
print(f"Effects: {llm.effects}")
print(f"Is deterministic: {llm.is_deterministic}")

# If temperature=0 but still non-deterministic:
# - Check if morphism overrides is_deterministic
# - Verify temperature is actually being set
```

## See Also

- [Effect System Documentation](./effect_system_proposal.md)
- [IO Monad Implementation](./io_monad_implementation.md)
- [Categorical Laws with IO](./categorical_laws_with_io.md)
- [Cache Backend Documentation](../src/quiver/cache/README.md)
