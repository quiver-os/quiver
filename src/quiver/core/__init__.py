"""
Core categorical abstractions for Quiver.

This module provides the foundational Layer 1 (Base Category) components:
- DataType: Objects in our category
- Morphism: Arrows/morphisms between types
- ExecutionFunctor: Interpreter from syntax to semantics
- Composition operators: >> (sequential), @ (parallel)
"""

from .functor import ExecutionFunctor, execute
from .morphism import IdentityMorphism, Morphism, identity
from .types import DataType, Ty

__all__ = [
    # Types (objects)
    "DataType",
    "Ty",
    # Morphisms (arrows)
    "Morphism",
    "IdentityMorphism",
    "identity",
    # Execution
    "ExecutionFunctor",
    "execute",
]
