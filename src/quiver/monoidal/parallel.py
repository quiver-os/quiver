"""
Parallel composition utilities.

Provides helper functions for working with parallel morphisms
via the @ (tensor) operator.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quiver.core import Morphism


def parallel(*morphisms: Morphism) -> Morphism:
    """
    Create parallel composition of morphisms.

    Equivalent to f @ g @ h but more explicit.

    Args:
        *morphisms: Morphisms to compose in parallel

    Returns:
        Parallel composition (tensor product)

    Examples:
        >>> fetch_bills = APICall("bills", Query, Bills, ...)
        >>> fetch_legislators = APICall("legislators", Query, Legislators, ...)
        >>> both = parallel(fetch_bills, fetch_legislators)
        >>> # Equivalent to: fetch_bills @ fetch_legislators
    """
    if not morphisms:
        raise ValueError("Need at least one morphism for parallel composition")

    if len(morphisms) == 1:
        return morphisms[0]

    # Use DisCoPy's @ operator
    result = morphisms[0]
    for m in morphisms[1:]:
        result = result @ m  # type: ignore

    return result  # type: ignore


def get_parallel_cost(*morphisms: Morphism) -> float:
    """
    Calculate cost of parallel composition.

    In parallel execution, costs accumulate (we still pay for each operation).

    Args:
        *morphisms: Morphisms in parallel composition

    Returns:
        Total cost (sum of individual costs)
    """
    return sum(m.cost for m in morphisms)


def get_parallel_latency(*morphisms: Morphism) -> float:
    """
    Calculate latency of parallel composition.

    In parallel execution, latency is the maximum (slowest operation determines total time).

    Args:
        *morphisms: Morphisms in parallel composition

    Returns:
        Maximum latency
    """
    if not morphisms:
        return 0.0
    return max(m.latency for m in morphisms)


def split_data(data: Any, morphisms: list[Morphism]) -> list[Any]:
    """
    Split input data for parallel morphisms.

    For f @ g with input (x, y), splits to:
    - f gets x
    - g gets y

    Args:
        data: Input data (tuple/list)
        morphisms: List of morphisms

    Returns:
        List of data chunks, one per morphism
    """
    if isinstance(data, (tuple, list)):
        if len(data) != len(morphisms):
            raise ValueError(
                f"Data has {len(data)} elements but {len(morphisms)} morphisms"
            )
        return list(data)

    # If single value, broadcast to all morphisms
    return [data] * len(morphisms)


def merge_results(results: list[Any]) -> tuple:
    """
    Merge results from parallel morphisms into tuple.

    Args:
        results: List of results from parallel operations

    Returns:
        Tuple of results
    """
    return tuple(results)
