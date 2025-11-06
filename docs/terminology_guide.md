# Terminology Guide

Quiver provides two levels of API: **Friendly** (for beginners) and **Technical** (for contributors/researchers). You can use either - they're the same underneath!

## Quick Reference

| Friendly Term | Technical Term | What It Does |
|---------------|----------------|--------------|
| `Loop` | `TracedMorphism` | Morphism with feedback (state flows back) |
| `repeat_until(condition, step)` | `trace_until(...)` | Loop until condition is met |
| `repeat(morphism)` | `trace(...)` | Create a feedback loop |
| `stream(morphism)` | `trace_stream(...)` | Process items one at a time |
| `Pipeline` | `StreamMorphism` | Stream processing morphism |
| `StatefulPipeline` | `StatefulStreamMorphism` | Stream with state |
| `parallel(op1, op2)` | `op1 @ op2` | Run operations concurrently |
| `Optimization` | `TwoMorphism` | Pipeline optimization/rewrite |

## Visual Guide

### Loop (TracedMorphism)
```
┌─────────┐
│ process │◄──┐
└─────────┘   │
     │        │
     └────────┘ (state loops back)
```

Like a while loop, but compositional.

**Use when:** You need feedback, state management, or iteration.

### Pipeline (StreamMorphism)
```
input ──[step1]──[step2]──[step3]── output
```

Like Unix pipes or Python generators.

**Use when:** Processing large files, streaming data, memory efficiency.

### parallel (Monoidal Tensor)
```
       ┌─[operation1]─┐
input─┤                ├─ output
       └─[operation2]─┘
```

Like Promise.all() in JavaScript.

**Use when:** Running independent operations concurrently.

## Code Examples

### Using Friendly Names (Recommended for New Users)

```python
from quiver import Loop, repeat_until, Pipeline, parallel, stream

# Loop with condition (pagination)
fetch_all = repeat_until(
    condition=lambda state: state["has_more"] == False,
    step=fetch_page,
    initial_state={"page": 0},
    traced_type=PageState
)

# Stream processing
process_stream = stream(transform)
results = list(process_stream.execute_stream(data))

# Parallel execution
fetch_all_data = parallel(
    fetch_users,
    fetch_orders,
    fetch_inventory
)
```

### Using Technical Names (For Contributors)

```python
from quiver import TracedMorphism, trace_until, StreamMorphism

# Same functionality, different names
fetch_all = trace_until(
    inner=fetch_page,
    condition=lambda state: state["has_more"] == False,
    initial_state={"page": 0},
    traced_type=PageState
)

# Stream processing
process_stream = trace_stream(transform)

# Parallel with @ operator
fetch_all_data = fetch_users @ fetch_orders @ fetch_inventory
```

### Both Work Together!

You can mix and match:

```python
from quiver import Loop, TracedMorphism, repeat_until, trace_until

# These are equivalent:
loop1 = repeat_until(condition, step)
loop2 = trace_until(step, condition)

# Both are instances of the same classes:
assert isinstance(loop1, TracedMorphism)
assert isinstance(loop2, TracedMorphism)
```

## When to Use Which

### Use Friendly Names When:
- ✅ You're new to Quiver
- ✅ Writing user-facing code
- ✅ Building applications
- ✅ Showing examples to others
- ✅ You want self-documenting code

### Use Technical Names When:
- ✅ Contributing to Quiver
- ✅ Reading research papers
- ✅ Understanding the theory
- ✅ Discussing with category theorists
- ✅ Writing academic papers

## For Category Theorists

If you know category theory, here's the mapping:

| Quiver Friendly | Quiver Technical | Category Theory |
|-----------------|------------------|-----------------|
| `Loop` | `TracedMorphism` | Morphism in traced monoidal category |
| `repeat_until()` | `trace_until()` | Traced iteration (fixed point via trace) |
| `repeat()` | `trace()` | Trace operator Tr^U_{X,Y}: (X ⊗ U → Y ⊗ U) → (X → Y) |
| `stream()` | `trace_stream()` | Traced morphism with lazy evaluation |
| `Pipeline` | `StreamMorphism` | Stream functor |
| `parallel()` | `@` (tensor) | Monoidal product (⊗) |
| `Optimization` | `TwoMorphism` | 2-morphism (f ⇒ g) in bicategory |
| `>>` | `>>` | Composition (g ∘ f) |

All the category theory is still there - we just provide friendlier names for users who don't need to think about it!

## Migration Guide

### From Old Code (Technical Names Only)

**Before:**
```python
from quiver.traced import TracedMorphism, trace_until, StreamMorphism

fetcher = trace_until(fetch_page, stop_condition)
processor = StreamMorphism("process", ...)
parallel_fetch = fetch_users @ fetch_orders
```

**After (Friendly Names):**
```python
from quiver import Loop, repeat_until, Pipeline, parallel

fetcher = repeat_until(stop_condition, fetch_page)
processor = Pipeline("process", ...)
parallel_fetch = parallel(fetch_users, fetch_orders)
```

**Or Keep Using Technical Names:**
```python
from quiver import TracedMorphism, trace_until, StreamMorphism

# Everything still works exactly the same!
fetcher = trace_until(fetch_page, stop_condition)
processor = StreamMorphism("process", ...)
parallel_fetch = fetch_users @ fetch_orders
```

## FAQ

**Q: Which should I use?**
A: Use friendly names if you're new. Both work the same way.

**Q: Can I mix them?**
A: Yes! They're aliases, so use whatever makes your code clearer.

**Q: Will technical names be deprecated?**
A: No! Technical names are here to stay. Use whichever you prefer.

**Q: Do they have different performance?**
A: No, they're the exact same classes. Zero overhead.

**Q: Which do the docs use?**
A: User guides use friendly names. Theory docs use technical names. Examples show both.

**Q: I'm a researcher. Should I use friendly or technical?**
A: Use technical names for papers/theory. Friendly names for implementations/examples.

## Complete Terminology Map

### Core Concepts
| Friendly | Technical | Notes |
|----------|-----------|-------|
| - | `Morphism` | Base class (keep as is) |
| - | `DataType` | Type definition (keep as is) |
| - | `execute()` | Run a pipeline (keep as is) |
| - | `>>` | Composition operator (keep as is) |

### Morphism Types
| Friendly | Technical | Notes |
|----------|-----------|-------|
| - | `Transform` | Pure transformation (keep as is) |
| - | `Filter` | Pure filter (keep as is) |
| - | `APICall` | API morphism (keep as is) |
| - | `DatabaseQuery` | DB morphism (keep as is) |

### Layer 5: Traced Categories
| Friendly | Technical | Mathematical Name |
|----------|-----------|-------------------|
| `Loop` | `TracedMorphism` | Morphism in Tr(C) |
| `repeat()` | `trace()` | Tr^U_{X,Y} |
| `repeat_until()` | `trace_until()` | Traced iteration |
| `stream()` | `trace_stream()` | Traced stream functor |
| `Pipeline` | `StreamMorphism` | Stream morphism |
| `StatefulPipeline` | `StatefulStreamMorphism` | Stateful stream |

### Layer 2: Monoidal
| Friendly | Technical | Mathematical Name |
|----------|-----------|-------------------|
| `parallel()` | `@` operator | Tensor product (⊗) |

### Layer 6: Bicategorical
| Friendly | Technical | Mathematical Name |
|----------|-----------|-------------------|
| `Optimization` | `TwoMorphism` | 2-cell (α: f ⇒ g) |
| `optimize()` | `optimize()` | Apply rewrites |

---

**Bottom Line:** Use whatever makes you productive! Friendly for users, technical for theory. Both are first-class.
