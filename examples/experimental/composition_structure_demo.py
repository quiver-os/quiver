"""
Demonstration of composition flattening problem and solution.

This shows why preserving composition structure is important for SQL compilation.
"""

from quiver.core.types import DataType
from quiver.query import Q
from quiver.experimental.relations import Filter
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism
from quiver.backends import PostgreSQLBackend, SchemaMapping


# ============================================================================
# Setup: Types and Relations
# ============================================================================

print("=" * 80)
print("COMPOSITION FLATTENING: Problem Demonstration")
print("=" * 80)

# Define types
Gene = DataType("Gene", dict)
Protein = DataType("Protein", dict)
Disease = DataType("Disease", dict)

# Define relations
codes_for = InMemoryRelationalMorphism(
    "codes_for",
    Gene,
    Protein,
    relation_data={
        "BRCA1": {"BRCA1_protein"},
        "TP53": {"P53_protein"},
    }
)

associated_with = InMemoryRelationalMorphism(
    "associated_with",
    Protein,
    Disease,
    relation_data={
        "BRCA1_protein": {"breast_cancer", "ovarian_cancer"},
        "P53_protein": {"lung_cancer"},
    }
)

# Define filter
gene_filter = Filter(Gene, Q.chromosome == "17")


# ============================================================================
# THE PROBLEM: Composition Flattening
# ============================================================================

print("\n" + "=" * 80)
print("PART 1: THE PROBLEM - Composition Flattening")
print("=" * 80)

# Compose relations
query = gene_filter >> codes_for >> associated_with

print("\nQuery created:")
print(f"  {query}")

print("\nType of result:")
print(f"  {type(query).__name__}")
print(f"  Expected: ComposedMorphism or similar")
print(f"  Actual: {type(query).__name__}")

print("\nDomain and Codomain:")
print(f"  {query.dom.name} → {query.cod.name}")
print(f"  (Note: Protein is missing - intermediate type lost!)")

print("\nDoes it have composition structure?")
print(f"  hasattr(query, 'left'): {hasattr(query, 'left')}")
print(f"  hasattr(query, 'right'): {hasattr(query, 'right')}")
print(f"  Result: No public composition structure!")

print("\nDoes it have private composition info?")
print(f"  hasattr(query, '_is_composition'): {hasattr(query, '_is_composition')}")
print(f"  hasattr(query, '_left_morphism'): {hasattr(query, '_left_morphism')}")
print(f"  hasattr(query, '_right_morphism'): {hasattr(query, '_right_morphism')}")
print(f"  Result: Yes, but backend can't access these!")

if hasattr(query, '_is_composition'):
    print(f"\n  _is_composition: {query._is_composition}")
    if hasattr(query, '_left_morphism') and query._left_morphism:
        print(f"  _left_morphism: {query._left_morphism}")
        if hasattr(query._left_morphism, '_left_morphism'):
            print(f"    _left._left_morphism: {query._left_morphism._left_morphism}")
            print(f"    (This is the filter, but deeply nested!)")


# ============================================================================
# SQL COMPILATION ATTEMPT
# ============================================================================

print("\n" + "=" * 80)
print("PART 2: SQL COMPILATION - Filter Lost")
print("=" * 80)

# Setup PostgreSQL backend
schema_mapping = SchemaMapping(
    type_to_table={
        Gene: "genes",
        Protein: "proteins",
        Disease: "diseases"
    },
    relation_to_join={
        "codes_for": ("gene_protein", "gene_id", "protein_id"),
        "associated_with": ("protein_disease", "protein_id", "disease_id")
    }
)

backend = PostgreSQLBackend(schema_mapping=schema_mapping)

# Compile to SQL
sql = backend.compile(query)

print("\nGenerated SQL:")
print("-" * 40)
print(sql)
print("-" * 40)

print("\nProblem Analysis:")
if "WHERE" not in sql:
    print("  ✗ WHERE clause missing - filter was lost!")
else:
    print("  ✓ WHERE clause present")

if "chromosome" not in sql.lower():
    print("  ✗ Filter condition (chromosome = '17') not in SQL")
else:
    print("  ✓ Filter condition present")

if "protein" not in sql.lower():
    print("  ✗ Protein table missing - intermediate type lost!")
else:
    print("  ✓ Protein table present")


# ============================================================================
# WHAT WE WANT: Structure Preserved
# ============================================================================

print("\n" + "=" * 80)
print("PART 3: WHAT WE WANT - Structure Preservation")
print("=" * 80)

print("""
Ideally, composition should create a structured object:

    query = gene_filter >> codes_for >> associated_with

Should result in:

    ComposedMorphism(
        left=ComposedMorphism(
            left=Filter(Gene, Q.chromosome == "17"),
            right=InMemoryRelationalMorphism("codes_for", Gene, Protein)
        ),
        right=InMemoryRelationalMorphism("associated_with", Protein, Disease)
    )

With public attributes:
    query.left          # Access left side
    query.right         # Access right side
    query.left.left     # Access the filter!
    query.left.right    # Access codes_for relation

This would allow the backend to:
1. Traverse the composition tree
2. Find the Filter at query.left.left
3. Extract the expression Q.chromosome == "17"
4. Compile it to SQL: "chromosome = '17'"
5. See intermediate type Protein
6. Build proper JOIN chain: genes → proteins → diseases
7. Generate complete SQL with WHERE clause
""")


# ============================================================================
# COMPARISON: Flattened vs Structured
# ============================================================================

print("\n" + "=" * 80)
print("PART 4: COMPARISON - What Changes")
print("=" * 80)

print("""
┌─────────────────────┬──────────────────┬──────────────────────┐
│ Aspect              │ Current          │ With Structure       │
├─────────────────────┼──────────────────┼──────────────────────┤
│ Type                │ InMemoryRelMorph │ ComposedMorphism     │
│ query.left exists   │ ✗ No             │ ✓ Yes                │
│ query.right exists  │ ✗ No             │ ✓ Yes                │
│ Filter accessible   │ ✗ Private only   │ ✓ Public             │
│ Intermediate types  │ ✗ Lost           │ ✓ Preserved          │
│ SQL has WHERE       │ ✗ No             │ ✓ Yes                │
│ SQL has JOINs       │ ✓ Yes (guessed)  │ ✓ Yes (correct)      │
│ Optimization        │ ✗ Impossible     │ ✓ Possible           │
│ Execution           │ ✓ Fast           │ ✓ Fast (same)        │
└─────────────────────┴──────────────────┴──────────────────────┘
""")


# ============================================================================
# EXECUTION STILL WORKS
# ============================================================================

print("\n" + "=" * 80)
print("PART 5: EXECUTION - Still Works!")
print("=" * 80)

print("\nEven though compilation is broken, execution still works")
print("because the private _left/_right attributes are used:")

# Execute query
try:
    result = query.execute("BRCA1")
    print(f"\nquery.execute('BRCA1'):")
    print(f"  Result: {result}")
    print(f"  ✓ Execution works via _execute_composition()")
except Exception as e:
    print(f"  ✗ Execution failed: {e}")


# ============================================================================
# SIMPLE FIX DEMONSTRATION
# ============================================================================

print("\n" + "=" * 80)
print("PART 6: SIMPLE FIX - Manual Structure")
print("=" * 80)

print("""
A simple fix would be to expose _left/_right as public:

    class InMemoryRelationalMorphism(RelationalMorphism):
        def __rshift__(self, other):
            # ... existing code ...

            result._is_composition = True
            result._left_morphism = self
            result._right_morphism = other

            # ADD THESE LINES:
            result.left = self    # Public alias
            result.right = other  # Public alias

            return result

Then backend could access:
    if hasattr(query, 'left') and hasattr(query, 'right'):
        # Traverse composition
        left_sql = self.compile(query.left)
        right_sql = self.compile(query.right)
        # Combine properly
""")


# ============================================================================
# BETTER FIX: ComposedMorphism Class
# ============================================================================

print("\n" + "=" * 80)
print("PART 7: BETTER FIX - ComposedMorphism Class")
print("=" * 80)

print("""
Better approach: Create dedicated ComposedMorphism class

    class ComposedMorphism(RelationalMorphism):
        def __init__(self, left, right):
            super().__init__(
                name=f"({left.name} >> {right.name})",
                dom=left.dom,
                cod=right.cod,
                # ... compute cardinality, cost, etc.
            )
            self.left = left      # Always public
            self.right = right    # Always public

        def execute_impl(self, data):
            # Execute left, then right
            intermediate = self.left.execute(data)
            return self.right.execute(intermediate)

Then change InMemoryRelationalMorphism:

    class InMemoryRelationalMorphism(RelationalMorphism):
        def __rshift__(self, other):
            if isinstance(other, RelationalMorphism):
                return ComposedMorphism(self, other)  # ← Return structured
            return super().__rshift__(other)

Benefits:
  ✓ Clean separation of concerns
  ✓ Explicit structure preservation
  ✓ Easy to add optimization methods
  ✓ Backward compatible (with feature flag)
""")


# ============================================================================
# SUMMARY
# ============================================================================

print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

print("""
Problem:
  Composition flattening loses filter and intermediate type information,
  making it impossible for backends to generate proper SQL.

Root Cause:
  InMemoryRelationalMorphism.__rshift__() creates a new flattened morphism
  instead of preserving composition structure.

Impact:
  - SQL is incomplete (missing WHERE clauses)
  - Intermediate types are lost
  - Query optimization is impossible
  - Debugging is difficult

Solution:
  Create ComposedMorphism class that preserves structure with public
  left/right attributes, allowing backends to traverse and compile properly.

Migration:
  Add feature flag to enable gradually, ensuring backward compatibility.

Next Steps:
  1. Implement ComposedMorphism class
  2. Update backends to handle both types
  3. Test with real queries
  4. Enable by default
  5. Deprecate flattening
""")

print("\n" + "=" * 80)
print("See COMPOSITION_FLATTENING_ANALYSIS.md for detailed implementation plan")
print("=" * 80)
