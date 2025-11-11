"""
Experimental: Bicategories of Relations

This module implements bicategories of relations, extending Quiver's categorical
framework with relational morphisms, Frobenius structure, and relational ologs.

⚠️ EXPERIMENTAL: APIs may change significantly.

Key components:
- RelationalMorphism: Morphisms representing relations (not just functions)
- Cardinality: Constraints on relations (1:1, 1:N, N:N, etc.)
- FrobeniusStructure: Diagonal and codiagonal operations
- RelationalOlog: Knowledge representation with relational semantics

Mathematical foundation:
    Bicategories of relations are equivalent to unitary pretabular allegories.
    Every object is a Frobenius monoid with diagonal (copy) and codiagonal (merge).

References:
    - Carboni & Walters (1987): "Cartesian Bicategories I"
    - Patterson (2017): "Knowledge Representation in Bicategories of Relations"
    - Bird & de Moor (1997): "Algebra of Programming"
"""

from quiver.experimental.relations.morphism import (
    RelationalMorphism,
    Cardinality,
    RelationType,
)
from quiver.experimental.relations.frobenius import FrobeniusStructure
from quiver.experimental.relations.olog import RelationalOlog

# Backends
from quiver.experimental.relations.backends.memory import InMemoryRelationalMorphism

# Operations
from quiver.experimental.relations.operations import (
    IntersectionMorphism,
    UnionMorphism,
    Identity,
    Filter,
)

# Optional OWL integration (requires owlready2)
try:
    from quiver.experimental.relations.owl_integration import OWLRelationalOlog
    _OWL_AVAILABLE = True
except ImportError:
    _OWL_AVAILABLE = False
    OWLRelationalOlog = None

__all__ = [
    "RelationalMorphism",
    "Cardinality",
    "RelationType",
    "FrobeniusStructure",
    "RelationalOlog",
    "InMemoryRelationalMorphism",
    "IntersectionMorphism",
    "UnionMorphism",
    "Identity",
    "Filter",
]

# Add OWL integration if available
if _OWL_AVAILABLE:
    __all__.append("OWLRelationalOlog")
