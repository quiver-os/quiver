"""
Expression tree system for compilable query predicates.

This module provides an expression tree DSL that can be compiled to various
backend query languages (SQL, Cypher, SPARQL, etc.) while maintaining type safety
and supporting algebraic optimization.

Example:
    >>> from quiver.query import Field, and_, or_
    >>>
    >>> # Build expression tree
    >>> expr = (Field("chromosome") == "17") & (Field("score") > 0.9)
    >>>
    >>> # Compile to SQL
    >>> expr.compile_sql()
    "(chromosome = '17' AND score > 0.9)"
    >>>
    >>> # Compile to Cypher
    >>> expr.compile_cypher("g")
    "(g.chromosome = '17' AND g.score > 0.9)"
"""

from abc import ABC, abstractmethod
from typing import Any, List, Union, Optional
from enum import Enum


class ComparisonOp(Enum):
    """Comparison operators."""
    EQ = "="
    NE = "!="
    LT = "<"
    LE = "<="
    GT = ">"
    GE = ">="
    IN = "IN"
    LIKE = "LIKE"
    CONTAINS = "CONTAINS"  # For string containment
    STARTS_WITH = "STARTS WITH"  # Cypher-specific
    ENDS_WITH = "ENDS WITH"  # Cypher-specific


class BoolOp(Enum):
    """Boolean operators."""
    AND = "AND"
    OR = "OR"


class UnaryOp(Enum):
    """Unary operators."""
    NOT = "NOT"
    IS_NULL = "IS NULL"
    IS_NOT_NULL = "IS NOT NULL"


class Expression(ABC):
    """Base class for all expressions in the query DSL."""

    @abstractmethod
    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """
        Compile expression to SQL.

        Args:
            table_alias: Optional table alias for column references.

        Returns:
            SQL WHERE clause fragment.
        """
        pass

    @abstractmethod
    def compile_cypher(self, var_name: str = "n") -> str:
        """
        Compile expression to Cypher.

        Args:
            var_name: Variable name for node/relationship reference.

        Returns:
            Cypher WHERE clause fragment.
        """
        pass

    @abstractmethod
    def compile_sparql(self, var_name: str = "?x") -> str:
        """
        Compile expression to SPARQL.

        Args:
            var_name: Variable name for SPARQL variable.

        Returns:
            SPARQL FILTER clause fragment.
        """
        pass

    def __and__(self, other: "Expression") -> "BoolExpression":
        """Combine expressions with AND."""
        return BoolExpression(BoolOp.AND, self, other)

    def __or__(self, other: "Expression") -> "BoolExpression":
        """Combine expressions with OR."""
        return BoolExpression(BoolOp.OR, self, other)

    def __invert__(self) -> "UnaryExpression":
        """Negate expression with NOT (~expr)."""
        return UnaryExpression(UnaryOp.NOT, self)


class Field(Expression):
    """
    Represents a field/column/property in a data type.

    Example:
        >>> name_field = Field("name")
        >>> age_field = Field("age")
        >>>
        >>> # Use in comparisons
        >>> name_field == "Alice"
        >>> age_field > 18
    """

    def __init__(self, name: str):
        """
        Initialize field.

        Args:
            name: Field/column/property name.
        """
        self.name = name

    def __eq__(self, other: Any) -> "Comparison":
        """Field equals value."""
        return Comparison(self, ComparisonOp.EQ, other)

    def __ne__(self, other: Any) -> "Comparison":
        """Field not equals value."""
        return Comparison(self, ComparisonOp.NE, other)

    def __lt__(self, other: Any) -> "Comparison":
        """Field less than value."""
        return Comparison(self, ComparisonOp.LT, other)

    def __le__(self, other: Any) -> "Comparison":
        """Field less than or equal to value."""
        return Comparison(self, ComparisonOp.LE, other)

    def __gt__(self, other: Any) -> "Comparison":
        """Field greater than value."""
        return Comparison(self, ComparisonOp.GT, other)

    def __ge__(self, other: Any) -> "Comparison":
        """Field greater than or equal to value."""
        return Comparison(self, ComparisonOp.GE, other)

    def in_(self, values: List[Any]) -> "Comparison":
        """Field value is in list."""
        return Comparison(self, ComparisonOp.IN, values)

    def like(self, pattern: str) -> "Comparison":
        """Field matches SQL LIKE pattern."""
        return Comparison(self, ComparisonOp.LIKE, pattern)

    def contains(self, substring: str) -> "Comparison":
        """Field contains substring."""
        return Comparison(self, ComparisonOp.CONTAINS, substring)

    def starts_with(self, prefix: str) -> "Comparison":
        """Field starts with prefix."""
        return Comparison(self, ComparisonOp.STARTS_WITH, prefix)

    def ends_with(self, suffix: str) -> "Comparison":
        """Field ends with suffix."""
        return Comparison(self, ComparisonOp.ENDS_WITH, suffix)

    def is_null(self) -> "UnaryExpression":
        """Field is NULL."""
        return UnaryExpression(UnaryOp.IS_NULL, self)

    def is_not_null(self) -> "UnaryExpression":
        """Field is NOT NULL."""
        return UnaryExpression(UnaryOp.IS_NOT_NULL, self)

    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """Compile field reference to SQL."""
        if table_alias:
            return f"{table_alias}.{self.name}"
        return self.name

    def compile_cypher(self, var_name: str = "n") -> str:
        """Compile field reference to Cypher."""
        return f"{var_name}.{self.name}"

    def compile_sparql(self, var_name: str = "?x") -> str:
        """Compile field reference to SPARQL."""
        # In SPARQL, field access is typically via predicates
        return f"{var_name}"

    def __repr__(self) -> str:
        return f"Field({self.name!r})"


class Comparison(Expression):
    """
    Represents a comparison operation (=, !=, <, >, etc.).

    Example:
        >>> comp = Comparison(Field("age"), ComparisonOp.GT, 18)
        >>> comp.compile_sql()
        "age > 18"
    """

    def __init__(self, left: Union[Field, Expression], op: ComparisonOp, right: Any):
        """
        Initialize comparison.

        Args:
            left: Left side of comparison (usually a Field).
            op: Comparison operator.
            right: Right side value or expression.
        """
        self.left = left
        self.op = op
        self.right = right

    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """Compile comparison to SQL."""
        left_sql = self._compile_value_sql(self.left, table_alias)
        right_sql = self._compile_value_sql(self.right, table_alias)

        if self.op == ComparisonOp.IN:
            # IN operator needs special handling
            if isinstance(self.right, (list, tuple, set)):
                values = ", ".join(self._compile_value_sql(v, table_alias) for v in self.right)
                return f"{left_sql} IN ({values})"
            return f"{left_sql} IN {right_sql}"
        elif self.op == ComparisonOp.LIKE:
            return f"{left_sql} LIKE {right_sql}"
        elif self.op == ComparisonOp.CONTAINS:
            # SQL: use LIKE with wildcards
            return f"{left_sql} LIKE '%' || {right_sql} || '%'"
        elif self.op == ComparisonOp.STARTS_WITH:
            return f"{left_sql} LIKE {right_sql} || '%'"
        elif self.op == ComparisonOp.ENDS_WITH:
            return f"{left_sql} LIKE '%' || {right_sql}"
        else:
            return f"{left_sql} {self.op.value} {right_sql}"

    def compile_cypher(self, var_name: str = "n") -> str:
        """Compile comparison to Cypher."""
        left_cypher = self._compile_value_cypher(self.left, var_name)
        right_cypher = self._compile_value_cypher(self.right, var_name)

        if self.op == ComparisonOp.IN:
            if isinstance(self.right, (list, tuple, set)):
                values = [self._compile_value_cypher(v, var_name) for v in self.right]
                return f"{left_cypher} IN [{', '.join(values)}]"
            return f"{left_cypher} IN {right_cypher}"
        elif self.op == ComparisonOp.CONTAINS:
            return f"{left_cypher} CONTAINS {right_cypher}"
        elif self.op == ComparisonOp.STARTS_WITH:
            return f"{left_cypher} STARTS WITH {right_cypher}"
        elif self.op == ComparisonOp.ENDS_WITH:
            return f"{left_cypher} ENDS WITH {right_cypher}"
        else:
            return f"{left_cypher} {self.op.value} {right_cypher}"

    def compile_sparql(self, var_name: str = "?x") -> str:
        """Compile comparison to SPARQL."""
        left_sparql = self._compile_value_sparql(self.left, var_name)
        right_sparql = self._compile_value_sparql(self.right, var_name)

        if self.op == ComparisonOp.IN:
            if isinstance(self.right, (list, tuple, set)):
                # SPARQL: (x = a || x = b || ...)
                comparisons = [f"{left_sparql} = {self._compile_value_sparql(v, var_name)}"
                             for v in self.right]
                return f"({' || '.join(comparisons)})"
            return f"{left_sparql} IN ({right_sparql})"
        elif self.op == ComparisonOp.CONTAINS:
            return f"CONTAINS({left_sparql}, {right_sparql})"
        elif self.op == ComparisonOp.STARTS_WITH:
            return f"STRSTARTS({left_sparql}, {right_sparql})"
        elif self.op == ComparisonOp.ENDS_WITH:
            return f"STRENDS({left_sparql}, {right_sparql})"
        else:
            op_map = {
                ComparisonOp.EQ: "=",
                ComparisonOp.NE: "!=",
                ComparisonOp.LT: "<",
                ComparisonOp.LE: "<=",
                ComparisonOp.GT: ">",
                ComparisonOp.GE: ">=",
            }
            op_str = op_map.get(self.op, self.op.value)
            return f"{left_sparql} {op_str} {right_sparql}"

    def _compile_value_sql(self, value: Any, table_alias: Optional[str] = None) -> str:
        """Compile a value to SQL."""
        if isinstance(value, Expression):
            return value.compile_sql(table_alias)
        elif isinstance(value, str):
            # Escape single quotes
            escaped = value.replace("'", "''")
            return f"'{escaped}'"
        elif isinstance(value, bool):
            return "TRUE" if value else "FALSE"
        elif value is None:
            return "NULL"
        elif isinstance(value, (int, float)):
            return str(value)
        else:
            return str(value)

    def _compile_value_cypher(self, value: Any, var_name: str = "n") -> str:
        """Compile a value to Cypher."""
        if isinstance(value, Expression):
            return value.compile_cypher(var_name)
        elif isinstance(value, str):
            # Escape quotes
            escaped = value.replace("'", "\\'")
            return f"'{escaped}'"
        elif isinstance(value, bool):
            return "true" if value else "false"
        elif value is None:
            return "null"
        elif isinstance(value, (int, float)):
            return str(value)
        else:
            return str(value)

    def _compile_value_sparql(self, value: Any, var_name: str = "?x") -> str:
        """Compile a value to SPARQL."""
        if isinstance(value, Expression):
            return value.compile_sparql(var_name)
        elif isinstance(value, str):
            # SPARQL string literals
            escaped = value.replace('"', '\\"')
            return f'"{escaped}"'
        elif isinstance(value, bool):
            return "true" if value else "false"
        elif value is None:
            return "UNDEF"
        elif isinstance(value, (int, float)):
            return str(value)
        else:
            return str(value)

    def __repr__(self) -> str:
        return f"Comparison({self.left!r}, {self.op}, {self.right!r})"


class BoolExpression(Expression):
    """
    Represents a boolean operation (AND, OR).

    Example:
        >>> expr = BoolExpression(BoolOp.AND, Field("age") > 18, Field("name") == "Alice")
        >>> expr.compile_sql()
        "(age > 18 AND name = 'Alice')"
    """

    def __init__(self, op: BoolOp, left: Expression, right: Expression):
        """
        Initialize boolean expression.

        Args:
            op: Boolean operator (AND/OR).
            left: Left expression.
            right: Right expression.
        """
        self.op = op
        self.left = left
        self.right = right

    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """Compile boolean expression to SQL."""
        left_sql = self.left.compile_sql(table_alias)
        right_sql = self.right.compile_sql(table_alias)
        return f"({left_sql} {self.op.value} {right_sql})"

    def compile_cypher(self, var_name: str = "n") -> str:
        """Compile boolean expression to Cypher."""
        left_cypher = self.left.compile_cypher(var_name)
        right_cypher = self.right.compile_cypher(var_name)
        return f"({left_cypher} {self.op.value} {right_cypher})"

    def compile_sparql(self, var_name: str = "?x") -> str:
        """Compile boolean expression to SPARQL."""
        left_sparql = self.left.compile_sparql(var_name)
        right_sparql = self.right.compile_sparql(var_name)
        op_str = "&&" if self.op == BoolOp.AND else "||"
        return f"({left_sparql} {op_str} {right_sparql})"

    def __repr__(self) -> str:
        return f"BoolExpression({self.op}, {self.left!r}, {self.right!r})"


class UnaryExpression(Expression):
    """
    Represents a unary operation (NOT, IS NULL, etc.).

    Example:
        >>> expr = UnaryExpression(UnaryOp.NOT, Field("active") == True)
        >>> expr.compile_sql()
        "NOT (active = TRUE)"
    """

    def __init__(self, op: UnaryOp, operand: Union[Field, Expression]):
        """
        Initialize unary expression.

        Args:
            op: Unary operator.
            operand: Expression to apply operator to.
        """
        self.op = op
        self.operand = operand

    def compile_sql(self, table_alias: Optional[str] = None) -> str:
        """Compile unary expression to SQL."""
        if self.op in (UnaryOp.IS_NULL, UnaryOp.IS_NOT_NULL):
            # IS NULL is postfix
            operand_sql = self.operand.compile_sql(table_alias)
            return f"{operand_sql} {self.op.value}"
        else:
            # NOT is prefix
            operand_sql = self.operand.compile_sql(table_alias)
            return f"{self.op.value} ({operand_sql})"

    def compile_cypher(self, var_name: str = "n") -> str:
        """Compile unary expression to Cypher."""
        if self.op in (UnaryOp.IS_NULL, UnaryOp.IS_NOT_NULL):
            operand_cypher = self.operand.compile_cypher(var_name)
            return f"{operand_cypher} {self.op.value}"
        else:
            operand_cypher = self.operand.compile_cypher(var_name)
            return f"{self.op.value} ({operand_cypher})"

    def compile_sparql(self, var_name: str = "?x") -> str:
        """Compile unary expression to SPARQL."""
        if self.op == UnaryOp.NOT:
            operand_sparql = self.operand.compile_sparql(var_name)
            return f"!({operand_sparql})"
        elif self.op == UnaryOp.IS_NULL:
            operand_sparql = self.operand.compile_sparql(var_name)
            return f"!BOUND({operand_sparql})"
        elif self.op == UnaryOp.IS_NOT_NULL:
            operand_sparql = self.operand.compile_sparql(var_name)
            return f"BOUND({operand_sparql})"
        else:
            operand_sparql = self.operand.compile_sparql(var_name)
            return f"{self.op.value}({operand_sparql})"

    def __repr__(self) -> str:
        return f"UnaryExpression({self.op}, {self.operand!r})"


# Convenience functions for combining expressions

def and_(*exprs: Expression) -> Expression:
    """
    Combine multiple expressions with AND.

    Example:
        >>> expr = and_(
        ...     Field("age") > 18,
        ...     Field("name") == "Alice",
        ...     Field("active") == True
        ... )
    """
    if len(exprs) == 0:
        raise ValueError("and_() requires at least one expression")
    if len(exprs) == 1:
        return exprs[0]

    result = exprs[0]
    for expr in exprs[1:]:
        result = result & expr
    return result


def or_(*exprs: Expression) -> Expression:
    """
    Combine multiple expressions with OR.

    Example:
        >>> expr = or_(
        ...     Field("status") == "active",
        ...     Field("status") == "pending"
        ... )
    """
    if len(exprs) == 0:
        raise ValueError("or_() requires at least one expression")
    if len(exprs) == 1:
        return exprs[0]

    result = exprs[0]
    for expr in exprs[1:]:
        result = result | expr
    return result


def not_(expr: Expression) -> UnaryExpression:
    """
    Negate an expression with NOT.

    Example:
        >>> expr = not_(Field("active") == True)
    """
    return UnaryExpression(UnaryOp.NOT, expr)
