"""
Standard morphism type library.

Provides concrete morphism types that users can extend:

Pure Morphisms (Layer 3: No side effects):
- Transform: Pure data transformation
- Filter: Pure filter operation
- Join: Pure join between datasets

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
from .types import (
    APICall,
    DatabaseQuery,
    Filter,
    Join,
    LLMPrompt,
    MLModel,
    OntologyAlignment,
    SemanticMorphism,
    Transform,
)

__all__ = [
    "Transform",
    "Filter",
    "Join",
    "APICall",
    "DatabaseQuery",
    "MLModel",
    "LLMPrompt",
    "SemanticMorphism",
    "OntologyAlignment",
    "APIMorphism",
    "APIError",
]
