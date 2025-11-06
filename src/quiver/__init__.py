"""
Quiver: A Categorical Database Framework

Unifies all data operations (API calls, database queries, ML models, LLM prompts)
as morphisms in a category that compose via the >> operator.

Quick Start:
    >>> from quiver import Ty, Morphism, execute
    >>>
    >>> # Define types
    >>> Query = Ty("Query")
    >>> Result = Ty("Result")
    >>>
    >>> # Define morphism
    >>> class FetchData(Morphism):
    ...     def execute_impl(self, data):
    ...         return {"result": data["query"]}
    >>>
    >>> # Execute
    >>> fetch = FetchData("fetch", Query, Result)
    >>> result = execute(fetch, {"query": "test"})

Core concepts:
- DataType (Ty): Objects in our category
- Morphism: Arrows between types
- Composition: >> for sequential, @ for parallel
- ExecutionFunctor: Executes morphisms
"""

__version__ = "0.1.0"

# Core exports (Layer 1: Base Category)
from .core import (
    DataType,
    ExecutionFunctor,
    I,
    IdentityMorphism,
    Morphism,
    Ty,
    execute,
    get_max_latency,
    get_total_cost,
    identity,
    is_pure_query,
)

# Effects module (Layer 1.5: Effect Tracking)
from .effects import (
    API_CALL,
    DB_READ,
    DB_WRITE,
    DETERMINISTIC_IO,
    FILE_READ,
    FILE_WRITE,
    IO,
    LLM_CALL,
    PURE,
    Effect,
    forever,
    sequence,
    traverse,
    unless,
    when,
)

# Monoidal exports (Layer 2: Parallel Composition)
from .monoidal import ParallelExecutor, execute_parallel, parallel

# Plugin system exports
from .plugins import (
    QuiverPlugin,
    discover_plugins,
    get_morphism_type,
    get_plugin_info,
    list_plugins,
    register_plugin,
)

# Cache system exports
from .cache import CacheBackend, InMemoryCache, NullCache, SQLiteCache

# Morphism type library exports
from .morphisms import (
    APICall,
    APIError,
    APIMorphism,
    Batch,
    Branch,
    DatabaseQuery,
    Filter,
    Join,
    LLMPrompt,
    MLModel,
    OntologyAlignment,
    SemanticMorphism,
    Switch,
    Transform,
    batch,
    branch,
    switch,
)

# Traced category exports (Layer 5: Feedback and Streaming)
from .traced import (
    IteratedMorphism,
    StatefulStreamMorphism,
    StreamMorphism,
    TracedMorphism,
    lift_to_stream,
    trace,
    trace_stream,
    trace_until,
)

# User-friendly aliases (recommended for new users)
from .friendly import (
    Loop,  # = TracedMorphism
    Pipeline,  # = StreamMorphism
    StatefulPipeline,  # = StatefulStreamMorphism
    filter_by,  # Factory function for Filter
    map_over,  # Factory function for Batch
    repeat,  # = trace
    repeat_until,  # = trace_until
    stream,  # = trace_stream
    transform,  # Factory function for Transform
)

# Note: parallel is already exported from .monoidal above

__all__ = [
    # Version
    "__version__",
    # Types
    "DataType",
    "Ty",
    "I",
    # Morphisms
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
    # Effects module
    "Effect",
    "IO",
    "PURE",
    "DETERMINISTIC_IO",
    "API_CALL",
    "LLM_CALL",
    "FILE_READ",
    "FILE_WRITE",
    "DB_READ",
    "DB_WRITE",
    "sequence",
    "traverse",
    "forever",
    "when",
    "unless",
    # Monoidal (parallel composition)
    "parallel",
    "ParallelExecutor",
    "execute_parallel",
    # Plugin system
    "QuiverPlugin",
    "discover_plugins",
    "register_plugin",
    "list_plugins",
    "get_morphism_type",
    "get_plugin_info",
    # Cache system
    "CacheBackend",
    "NullCache",
    "InMemoryCache",
    "SQLiteCache",
    # Morphism types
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
    # Traced categories (Layer 5)
    "TracedMorphism",
    "IteratedMorphism",
    "StreamMorphism",
    "StatefulStreamMorphism",
    "trace",
    "trace_until",
    "trace_stream",
    "lift_to_stream",
    # User-friendly aliases
    "Loop",
    "Pipeline",
    "StatefulPipeline",
    "repeat",
    "repeat_until",
    "stream",
    # Factory functions
    "transform",
    "filter_by",
    "map_over",
]

# Auto-discover plugins (opt-out via environment variable)
import os

if os.getenv("QUIVER_NO_AUTO_DISCOVER") != "1":
    try:
        discover_plugins()
    except Exception:
        # Silently fail - plugins are optional
        pass
