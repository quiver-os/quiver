"""
Core categorical abstractions for Quiver.

This module provides the foundational Layer 1 (Base Category) components:
- DataType: Objects in our category
- Morphism: Arrows/morphisms between types
- ExecutionFunctor: Interpreter from syntax to semantics
- Composition operators: >> (sequential), @ (parallel)
- Utilities: Helper functions for analyzing morphisms
"""

from .functor import ExecutionFunctor, execute
from .morphism import IdentityMorphism, Morphism, identity
from .types import DataType, I, Ty
from .utils import get_max_latency, get_total_cost, is_pure_query

__all__ = [
    # Types (objects)
    "DataType",
    "Ty",
    "I",
    # Morphisms (arrows)
    "Morphism",
    "IdentityMorphism",
    "identity",
    # Execution
    "ExecutionFunctor",
    "execute",
    # Utilities
    "get_total_cost",
    "get_max_latency",
    "is_pure_query",
]
