"""
Backend implementations for relational morphisms.

Each backend provides concrete execution for relations against different data sources.
"""

from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism

__all__ = ["InMemoryRelationalMorphism"]
