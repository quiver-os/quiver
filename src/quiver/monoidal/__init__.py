"""
Monoidal structure for Quiver (Layer 2).

Provides parallel composition via @ operator and utilities for
working with tensor products.

The monoidal structure enables:
- Parallel composition: f @ g (execute f and g concurrently)
- Tensor products of types: A @ B
- Resource optimization (parallel operations can share cost/latency)
"""

from .executor import ParallelExecutor, execute_parallel
from .parallel import parallel

__all__ = [
    "parallel",
    "ParallelExecutor",
    "execute_parallel",
]
