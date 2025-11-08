"""Pipeline composition functions."""

from typing import Union, List
from quiver.core.morphism import Morphism


def pipeline(*operations: Morphism, name: str = None) -> Morphism:
    """
    Compose operations into a pipeline.

    Operations are executed sequentially (op1 >> op2 >> op3).
    Types must match: output of op1 must equal input of op2.

    Args:
        *operations: Operations to compose
        name: Optional pipeline name

    Returns:
        Composed pipeline (Morphism)

    Raises:
        ValueError: If no operations provided
        TypeError: If types don't match

    Example:
        >>> from quiver import operation, pipeline
        >>>
        >>> @operation(input="Query", output="Bills")
        >>> def fetch(query):
        >>>     return api.search(query)
        >>>
        >>> @operation(input="Bills", output="Bills")
        >>> def filter_active(bills):
        >>>     return [b for b in bills if b.status == "active"]
        >>>
        >>> @operation(input="Bills", output="int")
        >>> def count(bills):
        >>>     return len(bills)
        >>>
        >>> # Build pipeline
        >>> pipe = pipeline(
        >>>     fetch,
        >>>     filter_active,
        >>>     count,
        >>>     name="count_active_bills"
        >>> )
        >>>
        >>> # Run it
        >>> result = pipe.run({"state": "TX"})
        >>> print(result)  # 42
        >>>
        >>> # Debug mode
        >>> result = pipe.run({"state": "TX"}, debug=True)
        >>> # [DEBUG] Step 1/3: fetch (Query → Bills) ✓ 0.5s
        >>> # [DEBUG] Step 2/3: filter_active (Bills → Bills) ✓ 0.01s
        >>> # [DEBUG] Step 3/3: count (Bills → int) ✓ 0.001s
    """
    if not operations:
        raise ValueError("pipeline() requires at least one operation")

    # Compose with >> operator (sequential composition)
    composed = operations[0]
    for i, op in enumerate(operations[1:], 1):
        try:
            composed = composed >> op
        except TypeError as e:
            # Enhance error message with step numbers
            raise TypeError(
                f"Cannot compose operations in pipeline at step {i}→{i+1}\n\n"
                f"  Step {i}: {operations[i-1].name} outputs {operations[i-1].cod.name}\n"
                f"  Step {i+1}: {op.name} expects {op.dom.name}\n\n"
                f"Type mismatch: {operations[i-1].cod.name} ≠ {op.dom.name}\n\n"
                f"Original error: {e}"
            ) from e

    # Set custom name if provided
    if name:
        composed.name = name

    return composed


def parallel(*operations: Morphism, name: str = None) -> Morphism:
    """
    Run operations in parallel.

    All operations receive the same input (or tuple of inputs).
    Outputs are collected as a tuple.

    Args:
        *operations: Operations to run in parallel
        name: Optional name

    Returns:
        Parallel composition (Morphism)

    Raises:
        ValueError: If no operations provided

    Example:
        >>> from quiver import operation, parallel, pipeline
        >>>
        >>> # Two operations that both take Config
        >>> @operation(input="Config", output="DatasetList")
        >>> def fetch_datasets(config):
        >>>     return api.get_datasets()
        >>>
        >>> @operation(input="Config", output="HashMapping")
        >>> def get_stored_hashes(config):
        >>>     return db.query("SELECT id, hash FROM datasets")
        >>>
        >>> # Run both in parallel
        >>> both = parallel(fetch_datasets, get_stored_hashes)
        >>>
        >>> # Result is tuple (DatasetList, HashMapping)
        >>> datasets, hashes = both.run(config)
        >>>
        >>> # Can compose with operation that takes tuple
        >>> @operation(
        >>>     input=("DatasetList", "HashMapping"),
        >>>     output="ChangedDatasets"
        >>> )
        >>> def compare(data):
        >>>     datasets, hashes = data  # Tuple unpacking
        >>>     return [d for d in datasets if d.hash != hashes.get(d.id)]
        >>>
        >>> # Full pipeline
        >>> pipe = pipeline(
        >>>     parallel(fetch_datasets, get_stored_hashes),
        >>>     compare,
        >>>     download_changed
        >>> )
    """
    if not operations:
        raise ValueError("parallel() requires at least one operation")

    # Compose with @ operator (tensor product / parallel composition)
    composed = operations[0]
    for op in operations[1:]:
        composed = composed @ op

    if name:
        composed.name = name

    return composed


def batch(
    operation: Morphism,
    parallel_exec: bool = True,
    workers: int = None,
    fail_fast: bool = True,
    name: str = None,
) -> Morphism:
    """
    Create batch operation that processes lists.

    Converts operation A → B into List[A] → List[B].
    Each item in the list is processed by the operation.

    Args:
        operation: Single-item operation (A → B)
        parallel_exec: Run items in parallel (default True for pure operations)
        workers: Number of parallel workers (None = auto)
        fail_fast: Stop on first error (default True)
        name: Optional custom name

    Returns:
        Batch operation (Morphism)

    Raises:
        ValueError: If operation is None

    Example:
        >>> from quiver import operation, batch
        >>>
        >>> # Operation for single bill
        >>> @operation(input="BillID", output="Bill", effects="api")
        >>> def fetch_single_bill(bill_id):
        >>>     return api.get_bill(bill_id)
        >>>
        >>> # Batch operation for list of bill IDs
        >>> fetch_many_bills = batch(
        >>>     fetch_single_bill,
        >>>     parallel_exec=True,
        >>>     workers=10
        >>> )
        >>>
        >>> # Process list
        >>> bill_ids = ["HB-123", "HB-456", "HB-789"]
        >>> bills = fetch_many_bills.run(bill_ids)
        >>> # Returns: [Bill, Bill, Bill]
        >>>
        >>> # With error handling
        >>> fetch_tolerant = batch(
        >>>     fetch_single_bill,
        >>>     fail_fast=False  # Collect all errors
        >>> )
        >>> results = fetch_tolerant.run(bill_ids)
        >>> # Some items may be errors: [Bill, {"error": "...", "item": "HB-456"}, Bill]
    """
    if operation is None:
        raise ValueError("batch() requires an operation")

    from quiver.morphisms import Batch

    return Batch(
        operation,
        parallel=parallel_exec,
        fail_fast=fail_fast,
        name=name
    )
