"""
Effects module for Quiver.

Provides type-safe effect tracking and IO monad for composable side effects.

Core Abstractions:
- Effect: Enum classifying side effects (IO, NETWORK, DATABASE, RANDOM, TIME)
- IO: Monad for describing deferred computations with effects

Usage:
    >>> from quiver.effects import Effect, IO
    >>>
    >>> # Define an effectful computation
    >>> def fetch_data(url: str) -> IO[str]:
    ...     return IO(lambda: requests.get(url).text)
    >>>
    >>> # Compose (pure - no execution yet)
    >>> pipeline = fetch_data("https://api.example.com").map(parse_json)
    >>>
    >>> # Execute (impure - effects happen here)
    >>> result = pipeline.run()

Philosophy:
    Quiver separates pure composition (building pipelines) from impure execution
    (running them). This separation enables:
    - Type-safe effect tracking
    - Testability (mock descriptions, not side effects)
    - Optimization before execution
    - Categorical correctness

    The IO monad is the bridge between pure and impure code.
"""

from .cost import (
    ZERO_COST,
    Cost,
    CostEstimate,
    CostRange,
    DeterministicCost,
    ensure_cost_estimate,
)
from .io import IO, forever, sequence, traverse, unless, when
from .types import (
    API_CALL,
    DB_READ,
    DB_WRITE,
    DETERMINISTIC_IO,
    FILE_READ,
    FILE_WRITE,
    LLM_CALL,
    PURE,
    Effect,
)

__all__ = [
    # Effect type
    "Effect",
    # Effect constants
    "PURE",
    "DETERMINISTIC_IO",
    "API_CALL",
    "LLM_CALL",
    "FILE_READ",
    "FILE_WRITE",
    "DB_READ",
    "DB_WRITE",
    # IO monad
    "IO",
    # IO utilities
    "sequence",
    "traverse",
    "forever",
    "when",
    "unless",
    # Cost tracking
    "Cost",
    "CostEstimate",
    "DeterministicCost",
    "CostRange",
    "ZERO_COST",
    "ensure_cost_estimate",
]
