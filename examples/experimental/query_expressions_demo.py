"""
Query Expression Tree Demo

Demonstrates the quiver.query expression DSL for building type-safe,
compilable predicates that work across multiple backends.

This example shows:
1. Building expressions with the Q object
2. Compiling to SQL, Cypher, and SPARQL
3. Using expressions with Filter in relational queries
4. Complex biomedical query patterns
"""

from quiver.query import Q, Field, and_, or_, not_
from quiver.core.types import DataType
from quiver.experimental.relations import Filter

print("=" * 80)
print("Query Expression Tree Demo")
print("=" * 80)
print()

# ============================================================================
# Part 1: Basic Expression Building
# ============================================================================

print("Part 1: Basic Expression Building")
print("-" * 80)
print()

# Simple comparison
expr1 = Q.chromosome == "17"
print(f"Expression: Q.chromosome == '17'")
print(f"  Type: {type(expr1).__name__}")
print(f"  SQL: {expr1.compile_sql()}")
print(f"  Cypher: {expr1.compile_cypher('g')}")
print(f"  SPARQL: {expr1.compile_sparql('?gene')}")
print()

# Numeric comparison
expr2 = Q.score > 0.9
print(f"Expression: Q.score > 0.9")
print(f"  SQL: {expr2.compile_sql()}")
print(f"  Cypher: {expr2.compile_cypher('n')}")
print(f"  SPARQL: {expr2.compile_sparql('?x')}")
print()

# ============================================================================
# Part 2: Boolean Combinations
# ============================================================================

print("\nPart 2: Boolean Combinations")
print("-" * 80)
print()

# AND expression
and_expr = (Q.chromosome == "17") & (Q.score > 0.9)
print(f"Expression: (Q.chromosome == '17') & (Q.score > 0.9)")
print(f"  SQL: {and_expr.compile_sql()}")
print(f"  Cypher: {and_expr.compile_cypher('g')}")
print()

# OR expression
or_expr = (Q.status == "active") | (Q.status == "pending")
print(f"Expression: (Q.status == 'active') | (Q.status == 'pending')")
print(f"  SQL: {or_expr.compile_sql()}")
print(f"  Cypher: {or_expr.compile_cypher('n')}")
print()

# NOT expression
not_expr = ~(Q.deleted == True)
print(f"Expression: ~(Q.deleted == True)")
print(f"  SQL: {not_expr.compile_sql()}")
print(f"  Cypher: {not_expr.compile_cypher('n')}")
print()

# ============================================================================
# Part 3: Complex Expressions
# ============================================================================

print("\nPart 3: Complex Expressions")
print("-" * 80)
print()

# Nested boolean logic
complex_expr = (
    ((Q.chromosome == "17") & (Q.type == "protein_coding")) |
    (Q.manual_curated == True)
)
print("Expression:")
print("  ((Q.chromosome == '17') & (Q.type == 'protein_coding')) |")
print("  (Q.manual_curated == True)")
print(f"\nSQL:")
print(f"  {complex_expr.compile_sql()}")
print(f"\nCypher (var='g'):")
print(f"  {complex_expr.compile_cypher('g')}")
print()

# Using helper functions
multi_and = and_(
    Q.chromosome == "17",
    Q.type == "protein_coding",
    Q.score > 0.9,
    Q.manual_curated == True
)
print("Expression (using and_()):")
print("  and_(")
print("    Q.chromosome == '17',")
print("    Q.type == 'protein_coding',")
print("    Q.score > 0.9,")
print("    Q.manual_curated == True")
print("  )")
print(f"\nSQL:")
print(f"  {multi_and.compile_sql()}")
print()

# ============================================================================
# Part 4: Advanced Operators
# ============================================================================

print("\nPart 4: Advanced Operators")
print("-" * 80)
print()

# IN operator
in_expr = Q.chromosome.in_(["17", "13", "19", "X", "Y"])
print("Expression: Q.chromosome.in_(['17', '13', '19', 'X', 'Y'])")
print(f"  SQL: {in_expr.compile_sql()}")
print(f"  Cypher: {in_expr.compile_cypher('g')}")
print()

# CONTAINS (string matching)
contains_expr = Q.description.contains("cancer")
print("Expression: Q.description.contains('cancer')")
print(f"  SQL: {contains_expr.compile_sql()}")
print(f"  Cypher: {contains_expr.compile_cypher('n')}")
print(f"  SPARQL: {contains_expr.compile_sparql('?x')}")
print()

# STARTS WITH
starts_expr = Q.name.starts_with("BRCA")
print("Expression: Q.name.starts_with('BRCA')")
print(f"  SQL: {starts_expr.compile_sql()}")
print(f"  Cypher: {starts_expr.compile_cypher('g')}")
print(f"  SPARQL: {starts_expr.compile_sparql('?gene')}")
print()

# ENDS WITH
ends_expr = Q.name.ends_with("_HUMAN")
print("Expression: Q.name.ends_with('_HUMAN')")
print(f"  Cypher: {ends_expr.compile_cypher('p')}")
print()

# NULL handling
null_expr = Q.deleted_at.is_null()
not_null_expr = Q.created_at.is_not_null()
print("Expression: Q.deleted_at.is_null()")
print(f"  SQL: {null_expr.compile_sql()}")
print()
print("Expression: Q.created_at.is_not_null()")
print(f"  SQL: {not_null_expr.compile_sql()}")
print()

# ============================================================================
# Part 5: Using with Filter in Relational Queries
# ============================================================================

print("\nPart 5: Using with Filter in Relational Queries")
print("-" * 80)
print()

# Define types
Gene = DataType("Gene", dict)
Protein = DataType("Protein", dict)
Disease = DataType("Disease", dict)

# Create filters using expressions
print("1. Simple filter:")
chr17_filter = Filter(Gene, Q.chromosome == "17")
print(f"   Filter: chromosome == '17'")
print(f"   Can compile? {chr17_filter.can_compile()}")
print(f"   SQL: {chr17_filter.compile_sql()}")
print(f"   Cypher: {chr17_filter.compile_cypher('g')}")
print()

# Complex filter
print("2. Complex filter:")
tumor_suppressor_filter = Filter(
    Gene,
    (Q.chromosome == "17") & (Q.function.contains("tumor suppressor"))
)
print(f"   Filter: (chromosome == '17') & (function contains 'tumor suppressor')")
print(f"   SQL: {tumor_suppressor_filter.compile_sql()}")
print(f"   Cypher: {tumor_suppressor_filter.compile_cypher('g')}")
print()

# Multi-condition filter
print("3. Multi-condition filter:")
high_quality_genes = Filter(
    Gene,
    and_(
        Q.chromosome.in_(["17", "13", "19"]),
        Q.type == "protein_coding",
        Q.confidence > 0.95,
        Q.manually_reviewed == True
    )
)
print("   Filter: high quality protein-coding genes on chr 17/13/19")
print(f"   SQL:")
print(f"     {high_quality_genes.compile_sql()}")
print()

# ============================================================================
# Part 6: Biomedical Query Patterns
# ============================================================================

print("\nPart 6: Biomedical Query Patterns")
print("-" * 80)
print()

print("1. Cancer gene identification:")
cancer_genes = Filter(
    Gene,
    or_(
        Q.name.starts_with("BRCA"),
        Q.name.starts_with("TP"),
        Q.description.contains("oncogene"),
        Q.description.contains("tumor suppressor")
    )
)
print("   Pattern: BRCA* or TP* genes, or genes with oncogene/tumor suppressor annotations")
print(f"   Cypher (for Neo4j):")
print(f"     {cancer_genes.compile_cypher('g')}")
print()

print("2. High-confidence protein coding genes:")
high_conf_genes = Filter(
    Gene,
    and_(
        Q.type == "protein_coding",
        Q.transcript_support_level.in_([1, 2]),  # TSL 1 or 2
        Q.manually_annotated == True,
        Q.ensembl_canonical == True
    )
)
print("   Pattern: protein-coding, TSL 1-2, manually annotated, canonical transcripts")
print(f"   SQL (for PostgreSQL):")
print(f"     {high_conf_genes.compile_sql()}")
print()

print("3. Disease filtering by prevalence and evidence:")
major_diseases = Filter(
    Disease,
    and_(
        Q.prevalence > 100000,  # > 100k cases
        or_(
            Q.evidence_level == "strong",
            Q.num_studies > 10
        ),
        Q.mondo_id.is_not_null()  # Has disease ontology ID
    )
)
print("   Pattern: prevalent diseases with strong evidence or many studies")
print(f"   SQL:")
print(f"     {major_diseases.compile_sql('d')}")
print()

print("4. Active protein drug targets:")
active_targets = Filter(
    Protein,
    and_(
        Q.druggability_score > 0.7,
        Q.num_approved_drugs > 0,
        Q.tissue_specificity.in_(["ubiquitous", "widespread"]),
        not_(Q.toxic_side_effects.contains("severe"))
    )
)
print("   Pattern: druggable proteins with approved drugs, excluding severe toxicity")
print(f"   Cypher:")
print(f"     {active_targets.compile_cypher('p')}")
print()

# ============================================================================
# Part 7: Comparison with Lambda Functions
# ============================================================================

print("\nPart 7: Comparison with Lambda Functions")
print("-" * 80)
print()

# Lambda version (flexible but not compilable)
print("Lambda version (in-memory execution only):")
lambda_filter = Filter(Gene, lambda g: g["chromosome"] == "17")
print(f"  Filter: lambda g: g['chromosome'] == '17'")
print(f"  Can compile? {lambda_filter.can_compile()}")
print("  → Must fetch all data, filter in Python")
print()

# Expression version (compilable to backends)
print("Expression version (compiles to backends):")
expr_filter = Filter(Gene, Q.chromosome == "17")
print(f"  Filter: Q.chromosome == '17'")
print(f"  Can compile? {expr_filter.can_compile()}")
print(f"  SQL: WHERE {expr_filter.compile_sql()}")
print(f"  Cypher: WHERE {expr_filter.compile_cypher('g')}")
print("  → Backend executes filtering efficiently")
print()

# ============================================================================
# Part 8: Table Aliases and Variable Names
# ============================================================================

print("\nPart 8: Table Aliases and Variable Names")
print("-" * 80)
print()

expr = (Q.chromosome == "17") & (Q.score > 0.9)

print("Same expression, different contexts:")
print()
print("SQL with no alias:")
print(f"  {expr.compile_sql()}")
print()
print("SQL with table alias 'genes':")
print(f"  {expr.compile_sql('genes')}")
print()
print("Cypher with variable 'g':")
print(f"  {expr.compile_cypher('g')}")
print()
print("Cypher with variable 'gene_node':")
print(f"  {expr.compile_cypher('gene_node')}")
print()
print("SPARQL with variable '?gene':")
print(f"  {expr.compile_sparql('?gene')}")
print()
print("SPARQL with variable '?g':")
print(f"  {expr.compile_sparql('?g')}")
print()

# ============================================================================
# Part 9: Real-World Query Compilation
# ============================================================================

print("\nPart 9: Real-World Query Compilation")
print("-" * 80)
print()

# Precision medicine query
precision_medicine_filter = Filter(
    Gene,
    and_(
        Q.chromosome.in_(["17", "13"]),
        or_(
            Q.function.contains("BRCA"),
            Q.function.contains("tumor suppressor")
        ),
        Q.pathogenic_variants > 0,
        Q.clinvar_significance.in_(["pathogenic", "likely_pathogenic"])
    )
)

print("Precision Medicine Query:")
print("  Find genes on chr 17/13 with BRCA or tumor suppressor function,")
print("  that have pathogenic variants in ClinVar")
print()

print("SQL (PostgreSQL backend):")
sql = precision_medicine_filter.compile_sql("g")
print(f"  SELECT * FROM genes g WHERE {sql}")
print()

print("Cypher (Neo4j backend):")
cypher = precision_medicine_filter.compile_cypher("g")
print(f"  MATCH (g:Gene) WHERE {cypher} RETURN g")
print()

print("SPARQL (Bio2RDF endpoint):")
sparql = precision_medicine_filter.compile_sparql("?gene")
print(f"  SELECT ?gene WHERE {{")
print(f"    ?gene rdf:type bio:Gene .")
print(f"    FILTER({sparql})")
print(f"  }}")
print()

# ============================================================================
# Summary
# ============================================================================

print("=" * 80)
print("Summary")
print("=" * 80)
print()
print("✓ Expression trees provide type-safe, compilable predicates")
print("✓ Q object gives clean syntax: Q.field == value")
print("✓ Compiles to SQL, Cypher, SPARQL with proper escaping")
print("✓ Supports all standard operators: ==, !=, <, >, IN, LIKE, etc.")
print("✓ Boolean logic: AND (&), OR (|), NOT (~)")
print("✓ NULL handling: is_null(), is_not_null()")
print("✓ String matching: contains(), starts_with(), ends_with()")
print("✓ Integrates seamlessly with Filter in relational queries")
print()
print("Next steps:")
print("  1. Use expressions in Filter for backend-compiled queries")
print("  2. Build backend adapters (PostgreSQL, Neo4j, SPARQL)")
print("  3. Add automatic query optimization based on expression structure")
print("  4. Extend with more operators (REGEXP, GEO queries, etc.)")
print()
