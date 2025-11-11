"""
Backend adapters for universal query interface.

This module provides backend adapters that compile relational morphisms
to various database query languages and execute them.

Available backends:
- PostgreSQL: Compiles to SQL, executes against PostgreSQL databases
- (Future: Neo4j, SPARQL, REST, GraphQL)
"""

from .base import Backend, SchemaMapping, JoinSpec
from .postgresql import PostgreSQLBackend

__all__ = [
    "Backend",
    "SchemaMapping",
    "JoinSpec",
    "PostgreSQLBackend",
]
