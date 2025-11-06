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
    IdentityMorphism,
    Morphism,
    Ty,
    execute,
    identity,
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

__all__ = [
    # Version
    "__version__",
    # Types
    "DataType",
    "Ty",
    # Morphisms
    "Morphism",
    "IdentityMorphism",
    "identity",
    # Execution
    "ExecutionFunctor",
    "execute",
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
]

# Auto-discover plugins (opt-out via environment variable)
import os

if os.getenv("QUIVER_NO_AUTO_DISCOVER") != "1":
    try:
        discover_plugins()
    except Exception:
        # Silently fail - plugins are optional
        pass
