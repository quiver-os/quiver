"""
Tests for query expression tree system.

Tests the quiver.query module which provides a compilable DSL for building
type-safe predicates that work across multiple backends (SQL, Cypher, SPARQL).
"""

import pytest

from quiver.query import (
    Q,
    Field,
    Comparison,
    BoolExpression,
    UnaryExpression,
    ComparisonOp,
    BoolOp,
    UnaryOp,
    and_,
    or_,
    not_,
)


class TestField:
    """Tests for Field expressions."""

    def test_field_creation(self):
        """Test creating a field."""
        field = Field("chromosome")
        assert field.name == "chromosome"

    def test_field_equality(self):
        """Test field == value."""
        expr = Field("chromosome") == "17"
        assert isinstance(expr, Comparison)
        assert expr.left.name == "chromosome"
        assert expr.op == ComparisonOp.EQ
        assert expr.right == "17"

    def test_field_inequality(self):
        """Test field != value."""
        expr = Field("chromosome") != "17"
        assert isinstance(expr, Comparison)
        assert expr.op == ComparisonOp.NE

    def test_field_comparisons(self):
        """Test comparison operators."""
        assert (Field("score") > 0.9).op == ComparisonOp.GT
        assert (Field("score") >= 0.9).op == ComparisonOp.GE
        assert (Field("score") < 0.9).op == ComparisonOp.LT
        assert (Field("score") <= 0.9).op == ComparisonOp.LE

    def test_field_in(self):
        """Test IN operator."""
        expr = Field("chromosome").in_(["17", "13", "19"])
        assert expr.op == ComparisonOp.IN
        assert expr.right == ["17", "13", "19"]

    def test_field_like(self):
        """Test LIKE operator."""
        expr = Field("name").like("%BRCA%")
        assert expr.op == ComparisonOp.LIKE
        assert expr.right == "%BRCA%"

    def test_field_contains(self):
        """Test CONTAINS operator."""
        expr = Field("description").contains("cancer")
        assert expr.op == ComparisonOp.CONTAINS

    def test_field_starts_with(self):
        """Test STARTS WITH operator."""
        expr = Field("name").starts_with("BRCA")
        assert expr.op == ComparisonOp.STARTS_WITH

    def test_field_ends_with(self):
        """Test ENDS WITH operator."""
        expr = Field("name").ends_with("_HUMAN")
        assert expr.op == ComparisonOp.ENDS_WITH

    def test_field_is_null(self):
        """Test IS NULL operator."""
        expr = Field("deleted_at").is_null()
        assert isinstance(expr, UnaryExpression)
        assert expr.op == UnaryOp.IS_NULL

    def test_field_is_not_null(self):
        """Test IS NOT NULL operator."""
        expr = Field("created_at").is_not_null()
        assert isinstance(expr, UnaryExpression)
        assert expr.op == UnaryOp.IS_NOT_NULL


class TestQObject:
    """Tests for Q object syntactic sugar."""

    def test_q_attribute_access(self):
        """Test Q.field creates Field instance."""
        field = Q.chromosome
        assert isinstance(field, Field)
        assert field.name == "chromosome"

    def test_q_comparison(self):
        """Test Q.field == value."""
        expr = Q.chromosome == "17"
        assert isinstance(expr, Comparison)
        assert expr.left.name == "chromosome"
        assert expr.right == "17"

    def test_q_complex_expression(self):
        """Test complex expression with Q."""
        expr = (Q.chromosome == "17") & (Q.type == "protein_coding")
        assert isinstance(expr, BoolExpression)
        assert expr.op == BoolOp.AND


class TestBoolExpression:
    """Tests for boolean expressions."""

    def test_and_expression(self):
        """Test AND expression."""
        left = Field("age") > 18
        right = Field("active") == True
        expr = left & right

        assert isinstance(expr, BoolExpression)
        assert expr.op == BoolOp.AND
        assert expr.left == left
        assert expr.right == right

    def test_or_expression(self):
        """Test OR expression."""
        left = Field("status") == "active"
        right = Field("status") == "pending"
        expr = left | right

        assert isinstance(expr, BoolExpression)
        assert expr.op == BoolOp.OR

    def test_nested_bool_expressions(self):
        """Test nested boolean expressions."""
        a = Field("a") == 1
        b = Field("b") == 2
        c = Field("c") == 3

        expr = (a & b) | c
        assert isinstance(expr, BoolExpression)
        assert expr.op == BoolOp.OR
        assert isinstance(expr.left, BoolExpression)
        assert expr.left.op == BoolOp.AND

    def test_and_helper(self):
        """Test and_() helper function."""
        expr = and_(
            Field("age") > 18,
            Field("active") == True,
            Field("verified") == True
        )
        assert isinstance(expr, BoolExpression)
        # Should be ((a AND b) AND c)

    def test_or_helper(self):
        """Test or_() helper function."""
        expr = or_(
            Field("status") == "active",
            Field("status") == "pending",
            Field("status") == "processing"
        )
        assert isinstance(expr, BoolExpression)


class TestUnaryExpression:
    """Tests for unary expressions."""

    def test_not_expression(self):
        """Test NOT expression."""
        inner = Field("active") == True
        expr = ~inner  # Using ~ operator

        assert isinstance(expr, UnaryExpression)
        assert expr.op == UnaryOp.NOT
        assert expr.operand == inner

    def test_not_helper(self):
        """Test not_() helper function."""
        inner = Field("deleted") == True
        expr = not_(inner)

        assert isinstance(expr, UnaryExpression)
        assert expr.op == UnaryOp.NOT


class TestSQLCompilation:
    """Tests for compiling expressions to SQL."""

    def test_simple_comparison_sql(self):
        """Test compiling simple comparison to SQL."""
        expr = Field("chromosome") == "17"
        sql = expr.compile_sql()
        assert sql == "chromosome = '17'"

    def test_numeric_comparison_sql(self):
        """Test compiling numeric comparison to SQL."""
        expr = Field("score") > 0.9
        sql = expr.compile_sql()
        assert sql == "score > 0.9"

    def test_and_expression_sql(self):
        """Test compiling AND expression to SQL."""
        expr = (Field("chromosome") == "17") & (Field("score") > 0.9)
        sql = expr.compile_sql()
        assert sql == "(chromosome = '17' AND score > 0.9)"

    def test_or_expression_sql(self):
        """Test compiling OR expression to SQL."""
        expr = (Field("status") == "active") | (Field("status") == "pending")
        sql = expr.compile_sql()
        assert sql == "(status = 'active' OR status = 'pending')"

    def test_not_expression_sql(self):
        """Test compiling NOT expression to SQL."""
        expr = not_(Field("deleted") == True)
        sql = expr.compile_sql()
        assert sql == "NOT (deleted = TRUE)"

    def test_in_expression_sql(self):
        """Test compiling IN expression to SQL."""
        expr = Field("chromosome").in_(["17", "13", "19"])
        sql = expr.compile_sql()
        assert sql == "chromosome IN ('17', '13', '19')"

    def test_is_null_sql(self):
        """Test compiling IS NULL to SQL."""
        expr = Field("deleted_at").is_null()
        sql = expr.compile_sql()
        assert sql == "deleted_at IS NULL"

    def test_is_not_null_sql(self):
        """Test compiling IS NOT NULL to SQL."""
        expr = Field("created_at").is_not_null()
        sql = expr.compile_sql()
        assert sql == "created_at IS NOT NULL"

    def test_table_alias_sql(self):
        """Test compiling with table alias."""
        expr = Field("chromosome") == "17"
        sql = expr.compile_sql(table_alias="g")
        assert sql == "g.chromosome = '17'"

    def test_complex_expression_sql(self):
        """Test compiling complex nested expression to SQL."""
        expr = (
            ((Field("chromosome") == "17") & (Field("type") == "protein_coding"))
            | (Field("manual_curated") == True)
        )
        sql = expr.compile_sql()
        assert "chromosome = '17'" in sql
        assert "AND" in sql
        assert "OR" in sql
        assert "protein_coding" in sql

    def test_string_escaping_sql(self):
        """Test SQL string escaping."""
        expr = Field("name") == "O'Brien"
        sql = expr.compile_sql()
        # Single quotes should be escaped
        assert sql == "name = 'O''Brien'"


class TestCypherCompilation:
    """Tests for compiling expressions to Cypher."""

    def test_simple_comparison_cypher(self):
        """Test compiling simple comparison to Cypher."""
        expr = Field("chromosome") == "17"
        cypher = expr.compile_cypher("g")
        assert cypher == "g.chromosome = '17'"

    def test_and_expression_cypher(self):
        """Test compiling AND expression to Cypher."""
        expr = (Field("chromosome") == "17") & (Field("score") > 0.9)
        cypher = expr.compile_cypher("g")
        assert cypher == "(g.chromosome = '17' AND g.score > 0.9)"

    def test_or_expression_cypher(self):
        """Test compiling OR expression to Cypher."""
        expr = (Field("status") == "active") | (Field("status") == "pending")
        cypher = expr.compile_cypher("n")
        assert cypher == "(n.status = 'active' OR n.status = 'pending')"

    def test_in_expression_cypher(self):
        """Test compiling IN expression to Cypher."""
        expr = Field("chromosome").in_(["17", "13", "19"])
        cypher = expr.compile_cypher("g")
        assert cypher == "g.chromosome IN ['17', '13', '19']"

    def test_contains_cypher(self):
        """Test compiling CONTAINS to Cypher."""
        expr = Field("description").contains("cancer")
        cypher = expr.compile_cypher("n")
        assert cypher == "n.description CONTAINS 'cancer'"

    def test_starts_with_cypher(self):
        """Test compiling STARTS WITH to Cypher."""
        expr = Field("name").starts_with("BRCA")
        cypher = expr.compile_cypher("g")
        assert cypher == "g.name STARTS WITH 'BRCA'"

    def test_ends_with_cypher(self):
        """Test compiling ENDS WITH to Cypher."""
        expr = Field("name").ends_with("_HUMAN")
        cypher = expr.compile_cypher("p")
        assert cypher == "p.name ENDS WITH '_HUMAN'"


class TestSPARQLCompilation:
    """Tests for compiling expressions to SPARQL."""

    def test_simple_comparison_sparql(self):
        """Test compiling simple comparison to SPARQL."""
        expr = Field("chromosome") == "17"
        sparql = expr.compile_sparql("?gene")
        assert sparql == '?gene = "17"'

    def test_and_expression_sparql(self):
        """Test compiling AND expression to SPARQL."""
        expr = (Field("chromosome") == "17") & (Field("score") > 0.9)
        sparql = expr.compile_sparql("?g")
        assert "&&" in sparql
        assert "17" in sparql
        assert "0.9" in sparql

    def test_or_expression_sparql(self):
        """Test compiling OR expression to SPARQL."""
        expr = (Field("status") == "active") | (Field("status") == "pending")
        sparql = expr.compile_sparql("?x")
        assert "||" in sparql

    def test_not_expression_sparql(self):
        """Test compiling NOT expression to SPARQL."""
        expr = not_(Field("deleted") == True)
        sparql = expr.compile_sparql("?x")
        assert sparql.startswith("!(")

    def test_contains_sparql(self):
        """Test compiling CONTAINS to SPARQL."""
        expr = Field("description").contains("cancer")
        sparql = expr.compile_sparql("?x")
        assert "CONTAINS(" in sparql

    def test_starts_with_sparql(self):
        """Test compiling STARTS WITH to SPARQL."""
        expr = Field("name").starts_with("BRCA")
        sparql = expr.compile_sparql("?x")
        assert "STRSTARTS(" in sparql


class TestRealWorldExpressions:
    """Tests with realistic query patterns."""

    def test_biomedical_filter(self):
        """Test biomedical gene filter."""
        expr = (
            (Q.chromosome == "17") &
            (Q.type == "protein_coding") &
            (Q.score > 0.9)
        )

        # Should compile to all backends
        sql = expr.compile_sql()
        assert "chromosome = '17'" in sql
        assert "protein_coding" in sql

        cypher = expr.compile_cypher("g")
        assert "g.chromosome = '17'" in cypher

        sparql = expr.compile_sparql("?gene")
        assert "17" in sparql

    def test_complex_filtering_logic(self):
        """Test complex filtering logic."""
        tumor_suppressor = Q.function.contains("tumor suppressor")
        chr17 = Q.chromosome == "17"
        high_confidence = Q.confidence > 0.9

        expr = (chr17 & tumor_suppressor) | high_confidence

        sql = expr.compile_sql()
        # Should have proper grouping
        assert "OR" in sql
        assert "AND" in sql

    def test_null_handling(self):
        """Test NULL/missing value handling."""
        expr = (
            Q.deleted_at.is_null() &
            Q.created_at.is_not_null()
        )

        sql = expr.compile_sql()
        assert "IS NULL" in sql
        assert "IS NOT NULL" in sql

    def test_multi_value_filter(self):
        """Test IN with multiple values."""
        chromosomes = ["17", "13", "19", "X", "Y"]
        expr = Q.chromosome.in_(chromosomes)

        sql = expr.compile_sql()
        for chr in chromosomes:
            assert chr in sql
        assert "IN" in sql

    def test_pattern_matching(self):
        """Test pattern matching operations."""
        # BRCA genes
        expr = (
            Q.name.starts_with("BRCA") |
            Q.name.starts_with("TP") |
            Q.description.contains("breast cancer")
        )

        cypher = expr.compile_cypher("g")
        assert "STARTS WITH" in cypher
        assert "CONTAINS" in cypher
        assert "OR" in cypher
