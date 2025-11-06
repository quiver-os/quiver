"""
Parallel execution engine for monoidal morphisms.

Handles executing morphisms composed with @ operator,
optionally using concurrent execution.
"""

from __future__ import annotations

import concurrent.futures
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quiver.core import Morphism

from .parallel import merge_results, split_data


class ParallelExecutor:
    """
    Executor for parallel morphism composition.

    Can execute morphisms either:
    - Sequentially (safe, simple)
    - Concurrently (faster, using ThreadPoolExecutor)

    Examples:
        >>> executor = ParallelExecutor(parallel=True, max_workers=4)
        >>> both = fetch_bills @ fetch_legislators
        >>> results = executor.execute(both, query_data)
    """

    def __init__(
        self,
        parallel: bool = True,
        max_workers: int | None = None,
    ):
        """
        Create parallel executor.

        Args:
            parallel: If True, use concurrent execution. If False, execute sequentially.
            max_workers: Maximum worker threads (None = default from ThreadPoolExecutor)
        """
        self.parallel = parallel
        self.max_workers = max_workers

    def execute(
        self,
        morphism: Morphism,
        data: Any,
        cache: Any | None = None,
    ) -> Any:
        """
        Execute morphism (potentially parallel).

        Args:
            morphism: Morphism to execute (may be parallel composition)
            data: Input data
            cache: Optional cache backend

        Returns:
            Execution result
        """
        # Import here to avoid circular dependency
        from quiver.core import ExecutionFunctor

        # Check if this is a parallel composition
        if self._is_parallel_composition(morphism):
            return self._execute_parallel(morphism, data, cache)

        # Otherwise, use standard functor execution
        functor = ExecutionFunctor(cache=cache)
        return functor.execute(morphism, data)

    def _is_parallel_composition(self, morphism: Morphism) -> bool:
        """Check if morphism uses tensor product (@)."""
        # Check if the domain or codomain is a tensor product
        # DisCoPy represents tensor as Ty @ Ty
        return "@" in str(morphism.dom) or "@" in str(morphism.cod)

    def _execute_parallel(
        self,
        morphism: Morphism,
        data: Any,
        cache: Any | None,
    ) -> Any:
        """Execute parallel composition."""
        # For Phase 1, we extract the morphisms and execute them
        # In a full implementation, we'd analyze the diagram structure

        # Get list of morphisms in parallel
        morphisms = self._extract_parallel_morphisms(morphism)

        # Split input data
        data_chunks = split_data(data, morphisms)

        if self.parallel:
            # Execute concurrently
            results = self._execute_concurrent(morphisms, data_chunks, cache)
        else:
            # Execute sequentially
            results = self._execute_sequential(morphisms, data_chunks, cache)

        # Merge results
        return merge_results(results)

    def _extract_parallel_morphisms(self, morphism: Morphism) -> list[Morphism]:
        """
        Extract morphisms from parallel composition.

        For f @ g @ h, returns [f, g, h].
        """
        # Simplified extraction - walks the diagram structure
        # In a full implementation, this would properly parse DisCoPy diagrams
        from discopy import monoidal

        if isinstance(morphism, monoidal.Box) and not hasattr(morphism, "boxes"):
            return [morphism]

        # If it has boxes attribute, extract them
        if hasattr(morphism, "boxes"):
            return list(morphism.boxes)

        return [morphism]

    def _execute_sequential(
        self,
        morphisms: list[Morphism],
        data_chunks: list[Any],
        cache: Any | None,
    ) -> list[Any]:
        """Execute morphisms sequentially."""
        from quiver.core import ExecutionFunctor

        functor = ExecutionFunctor(cache=cache)
        results = []

        for morphism, data in zip(morphisms, data_chunks):
            result = functor.execute(morphism, data)
            results.append(result)

        return results

    def _execute_concurrent(
        self,
        morphisms: list[Morphism],
        data_chunks: list[Any],
        cache: Any | None,
    ) -> list[Any]:
        """Execute morphisms concurrently using threads."""
        from quiver.core import ExecutionFunctor

        def execute_one(morphism: Morphism, data: Any) -> Any:
            functor = ExecutionFunctor(cache=cache)
            return functor.execute(morphism, data)

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self.max_workers
        ) as executor:
            futures = [
                executor.submit(execute_one, m, d)
                for m, d in zip(morphisms, data_chunks)
            ]

            results = [future.result() for future in futures]

        return results


def execute_parallel(
    morphism: Morphism,
    data: Any,
    parallel: bool = True,
    max_workers: int | None = None,
    cache: Any | None = None,
) -> Any:
    """
    Execute morphism with parallel execution support.

    Convenience function.

    Args:
        morphism: Morphism to execute
        data: Input data
        parallel: Enable concurrent execution
        max_workers: Max worker threads
        cache: Optional cache backend

    Returns:
        Execution result

    Examples:
        >>> both = fetch_bills @ fetch_legislators
        >>> results = execute_parallel(both, query, parallel=True)
    """
    executor = ParallelExecutor(parallel=parallel, max_workers=max_workers)
    return executor.execute(morphism, data, cache=cache)
