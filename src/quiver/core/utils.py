"""Utility functions for working with morphisms and diagrams."""

from __future__ import annotations

from typing import TYPE_CHECKING, Union

from discopy import monoidal

if TYPE_CHECKING:
    from .morphism import Morphism


def get_total_cost(diagram: Union[monoidal.Diagram, "Morphism"]) -> float:
    """
    Calculate total cost of a composed query.

    Uses Layer 4 resource annotations to sum costs across all morphisms.

    Args:
        diagram: A morphism or composed diagram

    Returns:
        Total cost (sum of all morphism costs)

    Examples:
        >>> from quiver import get_total_cost
        >>> pipeline = fetch >> transform >> llm
        >>> total = get_total_cost(pipeline)
        >>> print(f"Total cost: ${total:.2f}")
    """
    from .morphism import Morphism

    if isinstance(diagram, Morphism):
        return diagram.cost

    # Sum costs of all boxes in composition
    total = 0.0
    for box in diagram.boxes:
        if isinstance(box, Morphism):
            total += box.cost

    return total


def get_max_latency(diagram: Union[monoidal.Diagram, "Morphism"]) -> float:
    """
    Calculate critical path latency.

    For sequential composition (>>): sums latencies
    For parallel composition (@): would take max (TODO: analyze diagram structure)

    Args:
        diagram: A morphism or composed diagram

    Returns:
        Maximum latency in milliseconds

    Examples:
        >>> from quiver import get_max_latency
        >>> pipeline = fetch >> transform >> analyze
        >>> latency = get_max_latency(pipeline)
        >>> print(f"Expected latency: {latency}ms")
    """
    from .morphism import Morphism

    if isinstance(diagram, Morphism):
        return diagram.latency

    # For now, conservatively sum all (sequential worst case)
    # TODO: Analyze diagram structure for parallelism
    total = 0.0
    for box in diagram.boxes:
        if isinstance(box, Morphism):
            total += box.latency

    return total


def is_pure_query(diagram: Union[monoidal.Diagram, "Morphism"]) -> bool:
    """
    Check if entire query is pure (no side effects).

    Pure queries can be:
    - Safely reordered
    - Cached indefinitely
    - Parallelized freely

    Args:
        diagram: A morphism or composed diagram

    Returns:
        True if all morphisms in the diagram are pure

    Examples:
        >>> from quiver import is_pure_query
        >>> transform_pipeline = filter >> map >> reduce
        >>> is_pure_query(transform_pipeline)  # True
        >>>
        >>> api_pipeline = fetch >> transform
        >>> is_pure_query(api_pipeline)  # False (fetch is effectful)
    """
    from .morphism import Morphism

    from ..effects import Effect

    if isinstance(diagram, Morphism):
        return diagram.effects == Effect.PURE

    # Query is pure if ALL boxes are pure
    for box in diagram.boxes:
        if isinstance(box, Morphism) and box.effects != Effect.PURE:
            return False

    return True
