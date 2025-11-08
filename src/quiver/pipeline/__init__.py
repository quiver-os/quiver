"""
Pipeline-centric API for Quiver v0.2.

User-friendly interface for building data pipelines without category theory terminology.

Core Concepts:
- operation: Decorator to create operations from functions
- Step: Base class for stateful operations
- pipeline: Compose operations sequentially
- parallel: Run operations in parallel
- batch: Process lists of items

Example:
    >>> from quiver import operation, Step, pipeline
    >>> from quiver.schema import from_openapi
    >>>
    >>> # Import types
    >>> api = from_openapi("api.yaml")
    >>> Bill = api.types.Bill
    >>>
    >>> # Create operations
    >>> @operation(input="Query", output=Bill)
    >>> def fetch_bill(query):
    >>>     return api.get(query)
    >>>
    >>> class FilterActive(Step):
    >>>     input_type = Bill
    >>>     output_type = Bill
    >>>
    >>>     def run(self, bill):
    >>>         return bill if bill.status == "active" else None
    >>>
    >>> # Build pipeline
    >>> pipe = pipeline(fetch_bill, FilterActive())
    >>> result = pipe.run({"id": 123})
"""

from .operation import operation
from .step import Step
from .composition import pipeline, parallel, batch
from .effects import parse_effect, EFFECT_MAP

__all__ = [
    "operation",
    "Step",
    "pipeline",
    "parallel",
    "batch",
    "parse_effect",
    "EFFECT_MAP",
]
