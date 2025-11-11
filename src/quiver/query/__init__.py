"""
Query expression DSL for Quiver.

This module provides a type-safe, compilable query expression language that works
across multiple backends (SQL, Cypher, SPARQL, etc.).

Example:
    >>> from quiver.query import Q, Field, and_, or_
    >>>
    >>> # Using Q object (recommended)
    >>> predicate = (Q.chromosome == "17") & (Q.score > 0.9)
    >>>
    >>> # Using Field objects directly
    >>> predicate = and_(
    ...     Field("chromosome") == "17",
    ...     Field("score") > 0.9
    ... )
    >>>
    >>> # Compile to different backends
    >>> predicate.compile_sql()
    >>> predicate.compile_cypher("g")
    >>> predicate.compile_sparql("?gene")
"""

from .expressions import (
    Expression,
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


class QObject:
    """
    Magic query object that creates Field instances via attribute access.

    This provides syntactic sugar for building query expressions:

        Q.chromosome == "17"

    is equivalent to:

        Field("chromosome") == "17"

    Example:
        >>> from quiver.query import Q
        >>>
        >>> # Simple comparison
        >>> Q.age > 18
        >>>
        >>> # Complex expression
        >>> predicate = (
        ...     (Q.chromosome == "17") &
        ...     (Q.type == "protein_coding") &
        ...     (Q.score > 0.9)
        ... )
        >>>
        >>> # Compile to SQL
        >>> predicate.compile_sql()
        "((chromosome = '17' AND type = 'protein_coding') AND score > 0.9)"
    """

    def __getattr__(self, name: str) -> Field:
        """
        Create a Field instance for any attribute access.

        Args:
            name: Field name.

        Returns:
            Field instance that can be used in comparisons.
        """
        if name.startswith("_"):
            # Don't intercept private attributes
            raise AttributeError(f"QObject has no attribute {name!r}")
        return Field(name)

    def __repr__(self) -> str:
        return "Q"


# Global Q object for convenient query building
Q = QObject()


# Export public API
__all__ = [
    # Core expression classes
    "Expression",
    "Field",
    "Comparison",
    "BoolExpression",
    "UnaryExpression",
    # Enums
    "ComparisonOp",
    "BoolOp",
    "UnaryOp",
    # Helper functions
    "and_",
    "or_",
    "not_",
    # Magic Q object
    "Q",
]
