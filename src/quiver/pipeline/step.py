"""Base class for pipeline steps."""

from typing import Any, Union
from quiver.core.morphism import Morphism
from quiver.core.types import DataType, Ty
from quiver.pipeline.effects import parse_effect


class Step(Morphism):
    """
    Base class for stateful pipeline steps.

    Subclass this for operations that need:
    - Configuration (API keys, URLs, parameters)
    - Stateful logic (connections, caches)
    - Custom initialization

    Class Attributes:
        input_type: Input data type (str, type, or DataType)
        output_type: Output data type (str, type, or DataType)
        effects: Effect string ("pure", "network", "database", etc.)
        cost: Estimated execution cost
        latency: Estimated latency in milliseconds

    Methods:
        run(data): Implement your logic here

    Example:
        >>> from quiver import Step
        >>>
        >>> class FetchBills(Step):
        >>>     input_type = "Query"
        >>>     output_type = "Bills"
        >>>     effects = "api"
        >>>     cost = 1.0
        >>>     latency = 500
        >>>
        >>>     def __init__(self, api_key: str):
        >>>         super().__init__()
        >>>         self.api_key = api_key
        >>>
        >>>     def run(self, query):
        >>>         return api.search(query, key=self.api_key)
        >>>
        >>> # Use it
        >>> fetch = FetchBills(api_key="abc123")
        >>> bills = fetch.run({"state": "TX"})
        >>>
        >>> # Or in pipeline
        >>> from quiver import pipeline
        >>> pipe = pipeline(fetch, process, store)
    """

    # Class attributes (override in subclass)
    input_type: Union[str, type, DataType] = None
    output_type: Union[str, type, DataType] = None
    effects: str = "pure"
    cost: float = 0.0
    latency: float = 0.0

    def __init__(self, name: str = None, **kwargs):
        """
        Initialize step.

        Args:
            name: Optional custom name (defaults to class name)
            **kwargs: Additional Morphism constructor args
        """
        # Validate class attributes
        if self.input_type is None or self.output_type is None:
            raise TypeError(
                f"{self.__class__.__name__} must define input_type and output_type\n\n"
                f"Example:\n"
                f"    class {self.__class__.__name__}(Step):\n"
                f"        input_type = 'Query'\n"
                f"        output_type = 'Bills'\n"
                f"        \n"
                f"        def run(self, data):\n"
                f"            return transformed_data\n"
            )

        # Convert types
        input_dt = _to_datatype(self.input_type)
        output_dt = _to_datatype(self.output_type)

        # Parse effects
        effect_enum = parse_effect(self.effects)

        # Initialize morphism
        super().__init__(
            name=name or self.__class__.__name__,
            dom=input_dt,
            cod=output_dt,
            cost=self.cost,
            latency=self.latency,
            **kwargs
        )

        # Override effects attribute (set by parse_effect)
        self.effects = effect_enum

    def run(self, data: Any) -> Any:
        """
        Run this step.

        Implement your transformation logic here.

        Args:
            data: Input data matching input_type

        Returns:
            Output data matching output_type

        Raises:
            NotImplementedError: If not implemented in subclass
        """
        raise NotImplementedError(
            f"Implement run() method in {self.__class__.__name__}\n\n"
            f"Example:\n"
            f"    def run(self, data):\n"
            f"        # Your transformation logic\n"
            f"        result = process(data)\n"
            f"        return result\n"
        )

    def execute_impl(self, data: Any) -> Any:
        """Execute (calls run())."""
        return self.run(data)

    def __repr__(self):
        effect_str = str(self.effects).replace("Effect.", "").replace(" | ", "+")
        return f"{self.__class__.__name__} [{effect_str}]: {self.dom.name} → {self.cod.name}"


def _to_datatype(type_spec: Union[str, type, DataType]) -> DataType:
    """Convert type specification to DataType."""
    if isinstance(type_spec, DataType):
        return type_spec
    elif isinstance(type_spec, str):
        return Ty(type_spec)
    elif isinstance(type_spec, type):
        return Ty(type_spec.__name__, py_type=type_spec)
    else:
        raise TypeError(f"Invalid type specification: {type_spec}")
