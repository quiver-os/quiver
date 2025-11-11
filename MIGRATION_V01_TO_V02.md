# Migration Guide: Quiver v0.1 → v0.2

**Target Audience**: Existing Quiver users upgrading to v0.2
**Breaking Changes**: Terminology and primary API (backward compatible)
**Recommended Approach**: Gradual migration

---

## What's Changed

### Philosophy Shift

**v0.1**: Category theory first
- Morphisms, functors, monoidal categories
- `execute_impl()`, `Morphism` base class
- Manual type definitions

**v0.2**: Pipeline first
- Operations, steps, pipelines
- `run()`, `Step` base class, `@operation` decorator
- Schema imports (OpenAPI, JSON Schema, databases)

### Backward Compatibility

✅ **v0.1 code still works** - All existing code continues to function
✅ **Morphism still available** - Advanced users can still use `Morphism`
✅ **Core unchanged** - Categorical machinery unchanged underneath

---

## Quick Reference

| v0.1 (Category Theory) | v0.2 (Pipeline) | Notes |
|------------------------|-----------------|-------|
| `Morphism` | `Step` or `@operation` | New primary API |
| `execute_impl()` | `run()` | Method name change |
| `execute()` | `run()` | User-facing method |
| `Ty("TypeName")` | `from_openapi()` | Import from schemas |
| Manual type def | Schema integration | Auto-generate types |
| `Effect.NETWORK` | `effects="network"` | String-based effects |
| Composition with `>>` | `pipeline()` | Explicit function |
| Parallel with `@` | `parallel()` | Explicit function |

---

## Migration Patterns

### Pattern 1: Simple Function Morphism

**Before (v0.1)**:
```python
from quiver import Morphism, Ty, Effect

Number = Ty("Number")

class Double(Morphism):
    effects = Effect.PURE

    def __init__(self):
        super().__init__(name="double", dom=Number, cod=Number)

    def execute_impl(self, data):
        return data * 2

double = Double()
result = double.execute(5)
```

**After (v0.2)**:
```python
from quiver import operation

@operation(input="Number", output="Number")
def double(data):
    return data * 2

result = double.run(5)
```

**Benefits**:
- 80% less boilerplate
- Function-based (more Pythonic)
- Automatic morphism generation

---

### Pattern 2: Stateful Morphism with Configuration

**Before (v0.1)**:
```python
from quiver import Morphism, Ty, Effect

Query_T = Ty("Query")
Bills_T = Ty("Bills")

class FetchBills(Morphism):
    effects = Effect.NETWORK | Effect.TIME
    default_cost = 1.0

    def __init__(self, api_key: str):
        super().__init__(name="fetch_bills", dom=Query_T, cod=Bills_T)
        self.api_key = api_key

    def execute_impl(self, query):
        return api.search(query, key=self.api_key)

fetch = FetchBills(api_key="abc123")
bills = fetch.execute({"state": "TX"})
```

**After (v0.2)**:
```python
from quiver import Step

class FetchBills(Step):
    input_type = "Query"
    output_type = "Bills"
    effects = "api"  # Shorthand for network + time
    cost = 1.0

    def __init__(self, api_key: str):
        super().__init__()
        self.api_key = api_key

    def run(self, query):
        return api.search(query, key=self.api_key)

fetch = FetchBills(api_key="abc123")
bills = fetch.run({"state": "TX"})
```

**Benefits**:
- Class attributes instead of constructor
- Friendly effect names (`"api"` vs `Effect.NETWORK | Effect.TIME`)
- `run()` instead of `execute_impl()`

---

### Pattern 3: Type Definitions

**Before (v0.1)**:
```python
from quiver import Ty

# Manual definitions
Query_T = Ty("Query")
Bills_T = Ty("Bills")
Dataset_T = Ty("Dataset")
DatasetList_T = Ty("DatasetList")
BillList_T = Ty("BillList")
# ... 20 more types ...
```

**After (v0.2)**:
```python
from quiver.schema import from_openapi

# Import from API spec
api = from_openapi("legiscan_api.yaml")

# Access types
Query = api.types.Query
Bills = api.types.Bills
Dataset = api.types.Dataset
DatasetList = api.types.DatasetList
BillList = api.types.BillList
# ... all types auto-generated from schema
```

**Benefits**:
- No manual type definitions
- Types match actual API schema
- Automatic Pydantic validation
- Self-documenting

---

### Pattern 4: Pipeline Composition

**Before (v0.1)**:
```python
from quiver import execute

# Implicit composition with >>
pipeline = fetch_bills >> filter_active >> enrich_sponsors >> store_in_db

# Execute
result = execute(pipeline, query, debug=True)
```

**After (v0.2)**:
```python
from quiver import pipeline

# Explicit pipeline function
pipe = pipeline(
    fetch_bills,
    filter_active,
    enrich_sponsors,
    store_in_db,
    name="bill_processing"
)

# Run (debug is argument to run)
result = pipe.run(query, debug=True)
```

**Benefits**:
- Explicit composition (clearer intent)
- Named pipelines
- Better error messages (shows step numbers)

---

### Pattern 5: Parallel Execution

**Before (v0.1)**:
```python
from quiver.monoidal import execute_parallel

# Tensor product with @
both = fetch_datasets @ get_hashes

# Explicit parallel execution
datasets, hashes = execute_parallel(both, config, parallel=True)
```

**After (v0.2)**:
```python
from quiver import parallel

# Explicit parallel function
both = parallel(fetch_datasets, get_hashes)

# Run (parallelization automatic)
datasets, hashes = both.run(config)
```

**Benefits**:
- Clearer that operations run in parallel
- Automatic parallelization (no extra function)
- Named parallel compositions

---

### Pattern 6: Batch Processing

**Before (v0.1)**:
```python
from quiver.morphisms import Batch

fetch_one = FetchBill(...)
fetch_many = Batch(fetch_one, parallel=True)

bills = fetch_many.execute(bill_ids)
```

**After (v0.2)**:
```python
from quiver import batch

fetch_one = FetchBill(...)
fetch_many = batch(fetch_one, parallel_exec=True, workers=10)

bills = fetch_many.run(bill_ids)
```

**Benefits**:
- Explicit `workers` parameter
- Consistent API (`run()` instead of `execute()`)
- Better parameter names (`parallel_exec` vs `parallel`)

---

## Full Example: Threadbare Bill Ingestion

### Before (v0.1)

```python
from quiver import Morphism, Ty, Effect, execute

# Manual type definitions
Query_T = Ty("Query")
Bills_T = Ty("Bills")
BillList_T = Ty("BillList")

# Define morphisms
class FetchBills(Morphism):
    effects = Effect.NETWORK | Effect.TIME

    def __init__(self, api_key):
        super().__init__("fetch", Query_T, Bills_T)
        self.api_key = api_key

    def execute_impl(self, query):
        return api.search(query, key=self.api_key)

class FilterActive(Morphism):
    effects = Effect.PURE

    def __init__(self):
        super().__init__("filter", Bills_T, Bills_T)

    def execute_impl(self, bills):
        return [b for b in bills if b.status == "active"]

class StoreBills(Morphism):
    effects = Effect.DATABASE

    def __init__(self, db_url):
        super().__init__("store", Bills_T, Ty("Done"))
        self.db_url = db_url

    def execute_impl(self, bills):
        db.insert(bills)
        return "Done"

# Compose
fetch = FetchBills(api_key="...")
filter_op = FilterActive()
store = StoreBills(db_url="...")

pipeline_morphism = fetch >> filter_op >> store

# Execute
result = execute(pipeline_morphism, {"state": "TX"})
```

### After (v0.2)

```python
from quiver import Step, operation, pipeline
from quiver.schema import from_openapi

# Import types from API spec
api = from_openapi("legiscan_api.yaml")
Bills = api.types.Bills

# Define operations
class FetchBills(Step):
    input_type = "Query"
    output_type = Bills
    effects = "api"

    def __init__(self, api_key):
        super().__init__()
        self.api_key = api_key

    def run(self, query):
        return api.search(query, key=self.api_key)

@operation(input=Bills, output=Bills)
def filter_active(bills):
    return [b for b in bills if b.status == "active"]

class StoreBills(Step):
    input_type = Bills
    output_type = "Done"
    effects = "database"

    def __init__(self, db_url):
        super().__init__()
        self.db_url = db_url

    def run(self, bills):
        db.insert(bills)
        return "Done"

# Compose
pipe = pipeline(
    FetchBills(api_key="..."),
    filter_active,
    StoreBills(db_url="..."),
    name="bill_ingestion"
)

# Run
result = pipe.run({"state": "TX"})
```

**Improvements**:
- Types from OpenAPI spec (no manual definitions)
- Mix of `Step` classes and `@operation` functions
- Friendly effect names
- Explicit `pipeline()` composition
- `run()` instead of `execute()`

---

## Migration Strategy

### Option 1: Gradual (Recommended)

**Week 1**: Add schema imports
```python
# Add alongside existing code
from quiver.schema import from_openapi
api = from_openapi("api.yaml")

# Use new types in new morphisms
class NewFetchBills(Step):  # v0.2 style
    input_type = api.types.Query
    # ...

# Keep old morphisms as-is
class OldFetchBills(Morphism):  # v0.1 style still works
    # ...
```

**Week 2**: Convert simple morphisms to `@operation`
```python
# Convert pure functions first
@operation(input="Text", output="Text")
def uppercase(text):
    return text.upper()
```

**Week 3**: Convert stateful morphisms to `Step`
```python
class FetchData(Step):  # Convert from Morphism
    input_type = "Query"
    output_type = "Data"
    # Change execute_impl → run
    def run(self, query):
        return self.fetch(query)
```

**Week 4**: Use `pipeline()`, `parallel()`, `batch()`
```python
# Old: fetch >> process >> store
# New:
pipe = pipeline(fetch, process, store)
```

### Option 2: Big Bang (Advanced Users)

1. Create feature branch
2. Add schema imports
3. Convert all morphisms to v0.2 API
4. Update all compositions
5. Test thoroughly
6. Merge

---

## Common Issues

### Issue 1: Type Imports Fail

**Problem**:
```python
from quiver.schema import from_openapi
api = from_openapi("api.yaml")
Bill = api.types.Bill  # AttributeError: Type 'Bill' not found
```

**Solution**: Check schema file has the type defined
```bash
# Inspect loaded types
print(dir(api.types))  # List all available types
print(api.types._types.keys())  # Or access dict directly
```

### Issue 2: Effect String Typo

**Problem**:
```python
class MyStep(Step):
    effects = "netwrok"  # Typo!
```

**Solution**: Error message shows valid effects
```
ValueError: Unknown effect: 'netwrok'
Valid effects: api, database, db, file, io, llm, network, pure, random, time
```

### Issue 3: run() vs execute()

**Problem**: Old code uses `execute()`, new uses `run()`

**Solution**: Both work! `run()` is alias for `execute()`
```python
# Both work in v0.2
result = operation.run(data)
result = operation.execute(data)
```

---

## Advanced: Keeping Both APIs

You can use both v0.1 and v0.2 APIs in the same codebase:

```python
from quiver import operation, Step          # v0.2 API
from quiver.core import Morphism, Effect    # v0.1 API (advanced)

# Simple operation (v0.2)
@operation(input="Text", output="Text")
def uppercase(text):
    return text.upper()

# Advanced morphism (v0.1) - full control
class CustomMorphism(Morphism):
    effects = Effect.NETWORK | Effect.TIME

    def __init__(self):
        super().__init__("custom", dom=Ty("A"), cod=Ty("B"))

    def execute_impl(self, data):
        # Full categorical control
        return self.custom_logic(data)

    def cache_key(self, data):
        # Custom cache key logic
        return f"custom:{hash(data)}"

# They compose together!
from quiver import pipeline
pipe = pipeline(
    uppercase,       # v0.2 operation
    CustomMorphism() # v0.1 morphism
)
```

---

## Summary

| Aspect | v0.1 | v0.2 | Migration Effort |
|--------|------|------|------------------|
| **Type definitions** | Manual `Ty()` | Schema imports | Medium (one-time setup) |
| **Simple functions** | `Morphism` class | `@operation` | Easy (decorator) |
| **Stateful operations** | `Morphism` class | `Step` class | Easy (rename methods) |
| **Composition** | `>>` operator | `pipeline()` function | Easy (wrap in function) |
| **Parallel** | `@` operator | `parallel()` function | Easy (wrap in function) |
| **Effects** | `Effect.NETWORK` | `effects="network"` | Easy (string instead of enum) |
| **Execution** | `execute()` | `run()` | Easy (both work) |

**Recommended Timeline**: 2-4 weeks for gradual migration

---

## Questions?

See:
- `QUIVER_V02_API_DESIGN.md` - Full API specification
- `README.md` - Updated documentation
- `examples/` - Examples using v0.2 API

**Need Help?**: Open an issue at https://github.com/yourusername/quiver/issues
