"""
Standard morphism type library.

Provides concrete morphism types that users can extend:

Pure Morphisms (Layer 3: No side effects):
- Transform: Pure data transformation
- Filter: Pure filter operation
- Join: Pure join between datasets

Conditional Morphisms (Layer 3: Control flow):
- Branch: If/then/else branching based on predicate
- Switch: Multi-way branching (switch/case)

Effectful Morphisms (Layer 3: Have side effects):
- APICall: External API call
- DatabaseQuery: Database query operation
- MLModel: Machine learning model prediction
- LLMPrompt: Large language model prompt

Semantic Morphisms:
- SemanticMorphism: Ontology-aware transformation
- OntologyAlignment: LLM-powered ontology alignment

API Integration:
- APIMorphism: Base class for HTTP API integrations
- APIError: Exception for API failures
"""

from .api import APIError, APIMorphism
from .caching import CachedMorphism, with_cache
from .conditionals import Branch, Switch, branch, switch
from .types import (
    APICall,
    Batch,
    DatabaseQuery,
    Filter,
    Join,
    LLMPrompt,
    MLModel,
    OntologyAlignment,
    SemanticMorphism,
    Transform,
    batch,
)

__all__ = [
    "Transform",
    "Filter",
    "Join",
    "Branch",
    "Switch",
    "branch",
    "switch",
    "Batch",
    "batch",
    "APICall",
    "DatabaseQuery",
    "MLModel",
    "LLMPrompt",
    "SemanticMorphism",
    "OntologyAlignment",
    "APIMorphism",
    "APIError",
    "CachedMorphism",
    "with_cache",
]
