"""Function decorator for creating operations."""

from typing import Callable, Any, Union
from quiver.core.morphism import Morphism
from quiver.core.types import DataType, Ty
from quiver.pipeline.effects import parse_effect


def operation(
    input: Union[str, type, DataType],
    output: Union[str, type, DataType],
    effects: str = "pure",
    cost: float = 0.0,
    latency: float = 0.0,
    name: str = None,
):
    """
    Decorator to create an operation from a function.

    Converts a regular function into a Quiver operation that can be composed
    in pipelines.

    Args:
        input: Input type (string name, Python type, or DataType)
        output: Output type (string name, Python type, or DataType)
        effects: Effect string ("pure", "network", "database", "io", "api", "llm")
        cost: Estimated execution cost (arbitrary units)
        latency: Estimated latency in milliseconds
        name: Optional custom name (defaults to function name)

    Returns:
        Decorator that wraps function as Operation (Morphism)

    Example:
        >>> from quiver import operation
        >>>
        >>> # Simple pure transformation
        >>> @operation(input="Text", output="Text")
        >>> def uppercase(text):
        >>>     return text.upper()
        >>>
        >>> # API call with effects
        >>> @operation(input="Query", output="Bills", effects="api", cost=1.0, latency=500)
        >>> def fetch_bills(query):
        >>>     return api.search(query)
        >>>
        >>> # Use in pipeline
        >>> result = fetch_bills.run({"state": "TX"})
        >>>
        >>> # Or compose
        >>> from quiver import pipeline
        >>> pipe = pipeline(fetch_bills, process_bills, store_bills)
    """
    def decorator(func: Callable) -> Morphism:
        # Convert input/output to DataType
        input_type = _to_datatype(input)
        output_type = _to_datatype(output)

        # Parse effect string to Effect enum
        effect_enum = parse_effect(effects)

        # Get function name
        op_name = name or func.__name__

        # Create morphism class dynamically
        class GeneratedOperation(Morphism):
            """Auto-generated operation from function."""

            effects = effect_enum
            default_cost = cost
            default_latency = latency

            def __init__(self):
                super().__init__(
                    name=op_name,
                    dom=input_type,
                    cod=output_type,
                    cost=cost,
                    latency=latency,
                )
                self._func = func
                self._func_name = func.__name__
                self._func_doc = func.__doc__

            def execute_impl(self, data: Any) -> Any:
                """Execute the wrapped function."""
                return self._func(data)

            def run(self, data: Any, **kwargs) -> Any:
                """
                Friendly alias for execute.

                Args:
                    data: Input data
                    **kwargs: Additional execution options (debug, cache, etc.)

                Returns:
                    Output data
                """
                return self.execute(data, **kwargs)

            def __repr__(self):
                return f"Operation({op_name}: {input_type.name} → {output_type.name})"

            def __str__(self):
                effect_str = str(self.effects).replace("Effect.", "").replace(" | ", "+")
                return f"{op_name} [{effect_str}]: {input_type.name} → {output_type.name}"

        # Create instance and preserve function metadata
        instance = GeneratedOperation()
        instance.__doc__ = func.__doc__ or f"Operation: {input_type.name} → {output_type.name}"
        instance.__name__ = op_name

        return instance

    return decorator


def _to_datatype(type_spec: Union[str, type, DataType]) -> DataType:
    """
    Convert type specification to DataType.

    Args:
        type_spec: Type as string, Python type, or DataType

    Returns:
        DataType instance

    Raises:
        TypeError: If type_spec is invalid
    """
    if isinstance(type_spec, DataType):
        return type_spec
    elif isinstance(type_spec, str):
        return Ty(type_spec)
    elif isinstance(type_spec, type):
        # Python type - create DataType with validation
        return Ty(type_spec.__name__, py_type=type_spec)
    else:
        raise TypeError(
            f"Invalid type specification: {type_spec}\n"
            f"Expected: string, Python type, or DataType\n"
            f"Got: {type(type_spec)}"
        )
