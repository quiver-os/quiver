# Filter Compilation Strategies

**The Challenge**: How do we convert Python functions to backend query languages?

```python
# This Python code:
Filter(Gene, lambda g: g["chromosome"] == "17")

# Needs to become SQL:
WHERE chromosome = '17'

# Or Cypher:
WHERE g.chromosome = '17'

# Or SPARQL:
FILTER (?gene bio:chromosome "17")
```

---

## Approach 1: AST Introspection (What SQLAlchemy Does)

### How It Works

Parse the Python function's abstract syntax tree (AST) to extract the operations:

```python
import ast
import inspect

def compile_filter_predicate(func):
    """Compile Python lambda to SQL WHERE clause."""
    # Get the source code
    source = inspect.getsource(func)

    # Parse to AST
    tree = ast.parse(source)

    # Walk the AST
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            left = node.left  # g["chromosome"]
            op = node.ops[0]  # ==
            right = node.comparators[0]  # "17"

            # Extract field name
            if isinstance(left, ast.Subscript):
                field = left.slice.value  # "chromosome"

            # Extract value
            if isinstance(right, ast.Constant):
                value = right.value  # "17"

            # Generate SQL
            return f"WHERE {field} = '{value}'"
```

### Example Implementation

```python
class FilterCompiler:
    """Compile Python predicates to backend queries."""

    def __init__(self, backend):
        self.backend = backend

    def compile(self, filter_morphism):
        """Compile filter to backend-specific query."""
        predicate = filter_morphism.predicate
        source = inspect.getsource(predicate)
        tree = ast.parse(source)

        # Extract the lambda body
        lambda_node = tree.body[0].value

        return self._compile_expr(lambda_node.body)

    def _compile_expr(self, node):
        """Compile an AST expression node."""
        if isinstance(node, ast.Compare):
            return self._compile_comparison(node)
        elif isinstance(node, ast.BoolOp):
            return self._compile_bool_op(node)
        elif isinstance(node, ast.UnaryOp):
            return self._compile_unary_op(node)
        else:
            raise ValueError(f"Cannot compile {ast.dump(node)}")

    def _compile_comparison(self, node):
        """Compile comparison: a == b, a > b, etc."""
        left = self._compile_value(node.left)
        op = self._compile_op(node.ops[0])
        right = self._compile_value(node.comparators[0])

        if self.backend == "sql":
            return f"{left} {op} {right}"
        elif self.backend == "cypher":
            return f"{left} {op} {right}"
        elif self.backend == "sparql":
            return f"FILTER({left} {op} {right})"

    def _compile_value(self, node):
        """Compile a value expression."""
        if isinstance(node, ast.Subscript):
            # g["chromosome"] → column name
            field = node.slice.value
            return field
        elif isinstance(node, ast.Attribute):
            # g.chromosome → column name
            return node.attr
        elif isinstance(node, ast.Constant):
            # "17" → literal
            value = node.value
            if isinstance(value, str):
                return f"'{value}'"
            return str(value)
        elif isinstance(node, ast.Name):
            # Variable reference
            return node.id

    def _compile_op(self, node):
        """Compile operator."""
        op_map = {
            ast.Eq: "=",
            ast.NotEq: "!=",
            ast.Lt: "<",
            ast.LtE: "<=",
            ast.Gt: ">",
            ast.GtE: ">=",
        }
        return op_map.get(type(node), "=")

    def _compile_bool_op(self, node):
        """Compile AND/OR."""
        op = "AND" if isinstance(node.op, ast.And) else "OR"
        values = [self._compile_expr(v) for v in node.values]
        return f" {op} ".join(values)
```

### Usage Example

```python
# Define filter
filter_fn = lambda g: g["chromosome"] == "17" and g["type"] == "protein_coding"

# Compile to SQL
compiler = FilterCompiler("sql")
sql_where = compiler.compile(Filter(Gene, filter_fn))
print(sql_where)
# Output: chromosome = '17' AND type = 'protein_coding'

# Compile to Cypher
compiler = FilterCompiler("cypher")
cypher_where = compiler.compile(Filter(Gene, filter_fn))
print(cypher_where)
# Output: g.chromosome = '17' AND g.type = 'protein_coding'
```

### Limitations

**Pros**:
- Works for simple predicates
- Can generate efficient backend-native queries
- No runtime overhead

**Cons**:
- Only works for subset of Python
- Can't handle:
  - External variables (closures)
  - Complex function calls
  - Loops, comprehensions
  - Custom logic
- Brittle (breaks on lambdas defined in REPL, notebooks)

---

## Approach 2: Expression Trees (SQLAlchemy Style)

### How It Works

Instead of Python lambdas, use a DSL that builds an expression tree:

```python
from quiver.query import Field, and_, or_

# Instead of lambda:
# lambda g: g["chromosome"] == "17"

# Use expression builder:
Field("chromosome") == "17"
```

### Implementation

```python
class Field:
    """Represents a field in a data type."""

    def __init__(self, name):
        self.name = name

    def __eq__(self, other):
        return Comparison(self, "=", other)

    def __ne__(self, other):
        return Comparison(self, "!=", other)

    def __lt__(self, other):
        return Comparison(self, "<", other)

    def __gt__(self, other):
        return Comparison(self, ">", other)

    def __and__(self, other):
        return BoolOp("AND", self, other)

    def __or__(self, other):
        return BoolOp("OR", self, other)

    def in_(self, values):
        return InOp(self, values)

    def like(self, pattern):
        return Comparison(self, "LIKE", pattern)


class Comparison:
    """Represents a comparison operation."""

    def __init__(self, left, op, right):
        self.left = left
        self.op = op
        self.right = right

    def compile_sql(self):
        left = self._compile_value(self.left)
        right = self._compile_value(self.right)
        return f"{left} {self.op} {right}"

    def compile_cypher(self):
        left = self._compile_value(self.left)
        right = self._compile_value(self.right)
        return f"{left} {self.op} {right}"

    def _compile_value(self, val):
        if isinstance(val, Field):
            return val.name
        elif isinstance(val, str):
            return f"'{val}'"
        else:
            return str(val)

    def __and__(self, other):
        return BoolOp("AND", self, other)

    def __or__(self, other):
        return BoolOp("OR", self, other)


class BoolOp:
    """Represents AND/OR operation."""

    def __init__(self, op, left, right):
        self.op = op
        self.left = left
        self.right = right

    def compile_sql(self):
        left = self.left.compile_sql()
        right = self.right.compile_sql()
        return f"({left} {self.op} {right})"

    def compile_cypher(self):
        left = self.left.compile_cypher()
        right = self.right.compile_cypher()
        return f"({left} {self.op} {right})"


# Convenience functions
def and_(*exprs):
    result = exprs[0]
    for expr in exprs[1:]:
        result = result & expr
    return result

def or_(*exprs):
    result = exprs[0]
    for expr in exprs[1:]:
        result = result | expr
    return result
```

### Usage Example

```python
from quiver.query import Field, and_

# Build expression tree
chromosome_17 = Field("chromosome") == "17"
protein_coding = Field("type") == "protein_coding"
high_confidence = Field("score") > 0.9

# Combine with AND
predicate = and_(chromosome_17, protein_coding, high_confidence)

# Compile to SQL
print(predicate.compile_sql())
# Output: ((chromosome = '17' AND type = 'protein_coding') AND score > 0.9)

# Compile to Cypher
print(predicate.compile_cypher())
# Output: ((g.chromosome = '17' AND g.type = 'protein_coding') AND g.score > 0.9)

# Use in Filter
gene_filter = Filter(Gene, predicate)
query = gene_filter >> codes_for >> associated_with
```

### With Syntactic Sugar

```python
# Make it look more like lambdas with a special object
from quiver.query import Q

# Q is a magic object that builds expression trees
predicate = (
    (Q.chromosome == "17") &
    (Q.type == "protein_coding") &
    (Q.score > 0.9)
)

# Or using the Q object as a builder
predicate = Q.where(
    Q.chromosome == "17",
    Q.type == "protein_coding",
    Q.score > 0.9
)
```

### Limitations

**Pros**:
- Fully compilable to any backend
- Type-safe
- Can optimize expression trees
- Works everywhere (REPL, notebooks, etc.)

**Cons**:
- Not pure Python (different syntax)
- Users must learn the DSL
- Less flexible than full Python

---

## Approach 3: Hybrid Strategy (Recommended)

### How It Works

Try to compile simple predicates, fall back to in-memory filtering for complex ones:

```python
class SmartFilter(RelationalMorphism):
    """Filter that tries to compile, falls back to in-memory."""

    def __init__(self, type_obj, predicate):
        super().__init__(f"filter_{type_obj.name}", type_obj, type_obj)
        self.predicate = predicate
        self._compiled = None

        # Try to compile at construction time
        try:
            self._compiled = self._try_compile(predicate)
        except CompilationError:
            # Can't compile, will execute in-memory
            self._compiled = None

    def _try_compile(self, predicate):
        """Try to compile predicate to backend query."""
        # Use AST introspection for simple cases
        try:
            compiler = ASTFilterCompiler()
            return compiler.compile(predicate)
        except:
            raise CompilationError("Cannot compile predicate")

    def compile_for_backend(self, backend):
        """Compile to backend-specific query."""
        if self._compiled:
            # We successfully compiled it
            return backend.render_filter(self._compiled)
        else:
            # Can't compile, backend must fetch all and filter in-memory
            return None  # Signal: no backend filtering possible

    def execute_impl(self, data):
        """Execute filter (in-memory fallback)."""
        if isinstance(data, (list, set)):
            return {x for x in data if self.predicate(x)}
        else:
            return data if self.predicate(data) else None
```

### Usage Example

```python
# Simple filter: Can compile
simple = Filter(Gene, lambda g: g["chromosome"] == "17")

# Compile to SQL
sql = simple.compile_for_backend(PostgreSQL)
# Result: "WHERE chromosome = '17'"

# Compile to Cypher
cypher = simple.compile_for_backend(Neo4j)
# Result: "WHERE g.chromosome = '17'"

# Complex filter: Cannot compile (uses external function)
def is_oncogene(gene):
    return complex_ml_model.predict(gene) > 0.8

complex_filter = Filter(Gene, is_oncogene)

# Try to compile
sql = complex_filter.compile_for_backend(PostgreSQL)
# Result: None (cannot compile)

# Will execute in-memory instead:
# 1. Backend fetches all genes
# 2. Filter applied in Python
# 3. Results returned
```

### Query Optimization

```python
class QueryOptimizer:
    """Optimize queries based on compilation capability."""

    def optimize(self, query):
        """Optimize query for execution."""
        # If filter can compile, push to backend
        if self._can_compile(query):
            return self._push_to_backend(query)

        # If filter can't compile, try to minimize data transfer
        else:
            return self._minimize_transfer(query)

    def _minimize_transfer(self, query):
        """Minimize data transfer for in-memory filters."""
        # Strategy 1: Find compilable filters earlier in pipeline
        # Strategy 2: Apply coarse-grained filters on backend
        # Strategy 3: Use sampling/limits
        pass
```

---

## Approach 4: Multiple Filter Types

### Provide Both Options

```python
# Option 1: Python lambdas (flexible, may not compile)
Filter(Gene, lambda g: g["chromosome"] == "17")

# Option 2: Expression trees (always compiles)
Filter(Gene, Field("chromosome") == "17")

# Option 3: String predicates (backend-specific)
SQLFilter(Gene, "chromosome = '17'")
CypherFilter(Gene, "g.chromosome = '17'")
```

### Smart Detection

```python
class Filter:
    """Smart filter that accepts multiple predicate formats."""

    def __init__(self, type_obj, predicate):
        if isinstance(predicate, str):
            # String: Backend-specific
            self.predicate_type = "string"
            self.predicate = predicate
        elif isinstance(predicate, Expression):
            # Expression tree: Compilable
            self.predicate_type = "expression"
            self.predicate = predicate
        elif callable(predicate):
            # Function: Try to compile, fallback to in-memory
            self.predicate_type = "function"
            self.predicate = predicate
            self._try_compile()
```

---

## Approach 5: Deferred Compilation with Tracing

### How It Works

Execute the predicate once with a special "tracing" object that records operations:

```python
class TracingDict(dict):
    """Dict that records all operations."""

    def __init__(self):
        super().__init__()
        self.operations = []

    def __getitem__(self, key):
        self.operations.append(("getitem", key))
        return TracingValue(key)


class TracingValue:
    """Value that records comparisons."""

    def __init__(self, field):
        self.field = field

    def __eq__(self, other):
        return TracingComparison(self.field, "==", other)


class TracingComparison:
    """Records a comparison for later compilation."""

    def __init__(self, field, op, value):
        self.field = field
        self.op = op
        self.value = value

    def compile_sql(self):
        return f"{self.field} = '{self.value}'"


# Execute predicate with tracing object
tracer = TracingDict()
predicate = lambda g: g["chromosome"] == "17"
result = predicate(tracer)

# Result is a TracingComparison that can compile
print(result.compile_sql())
# Output: chromosome = '17'
```

### Limitations

Only works for simple predicates that don't use control flow.

---

## Recommended Strategy for Quiver

### Phase 1: Expression Trees (Now)

Use expression trees for guaranteed compilation:

```python
from quiver.query import Q

# Clean syntax
query = (
    Filter(Gene, Q.chromosome == "17") >>
    codes_for >>
    associated_with
)

# Always compiles to any backend
```

### Phase 2: Add Lambda Compilation (Later)

Add AST introspection for simple lambdas as syntactic sugar:

```python
# Also accept simple lambdas
query = (
    Filter(Gene, lambda g: g["chromosome"] == "17") >>
    codes_for >>
    associated_with
)

# Quiver introspects AST and converts to expression tree internally
```

### Phase 3: Hybrid Execution (Advanced)

Add fallback to in-memory filtering for complex predicates:

```python
# Complex predicate: Falls back to in-memory
query = (
    Filter(Gene, lambda g: complex_ml_model.predict(g) > 0.8) >>
    codes_for >>
    associated_with
)

# Quiver:
# 1. Tries to compile
# 2. Can't compile ML model call
# 3. Issues warning: "Filter will execute in-memory"
# 4. Fetches all genes from backend
# 5. Applies filter in Python
# 6. Continues with filtered results
```

---

## Comparison Table

| Approach | Compile Success | Flexibility | Backend Efficiency | User Experience |
|----------|----------------|-------------|-------------------|-----------------|
| AST Introspection | ~60% | Medium | High | Good (lambdas) |
| Expression Trees | 100% | Medium | High | Good (DSL) |
| Hybrid | ~80% | High | High | Excellent |
| String Predicates | 100% | Low | High | Poor (not portable) |
| Tracing | ~70% | Medium | High | Good (lambdas) |

---

## Implementation Priority

1. **Start with Expression Trees**: Guaranteed to work, clean API
2. **Add simple AST introspection**: For common lambda patterns
3. **Add hybrid fallback**: For complex cases
4. **Optimize**: Push compilable filters to backend, minimize data transfer for in-memory filters

This gives us:
- ✅ Universal compilation to any backend
- ✅ Type-safe queries
- ✅ Good user experience
- ✅ Flexibility for complex logic when needed
- ✅ Performance optimization opportunities

---

## Example: Full Implementation

```python
from quiver.query import Q, Field
from quiver.experimental.relations import Filter

# Expression tree (recommended)
filter1 = Filter(Gene, (Q.chromosome == "17") & (Q.type == "protein_coding"))

# Simple lambda (AST introspection)
filter2 = Filter(Gene, lambda g: g["chromosome"] == "17")

# Complex lambda (fallback to in-memory)
filter3 = Filter(Gene, lambda g: my_complex_function(g))

# Backend-specific (escape hatch)
from quiver.backends.sql import SQLFilter
filter4 = SQLFilter(Gene, "chromosome = '17' AND score > 0.9")

# All work, with appropriate compilation strategies
query = filter1 >> codes_for >> associated_with
results = query.compile(PostgreSQL)
```

This approach gives us the best of all worlds! 🚀
