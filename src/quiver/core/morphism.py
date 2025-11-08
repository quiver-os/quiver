"""
Core morphism abstraction for Quiver.

All operations (API calls, database queries, transforms, ML models, etc.)
are morphisms that compose via the >> operator.
"""

from __future__ import annotations

import hashlib
import json
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Generic, TypeVar

from discopy import monoidal

from ..effects import IO, Effect

if TYPE_CHECKING:
    from .types import DataType

# Type variables for morphism domain and codomain
S = TypeVar("S")  # Source/Domain type
T = TypeVar("T")  # Target/Codomain type


class Morphism(monoidal.Box, ABC, Generic[S, T]):
    """
    Abstract base class for all morphisms in Quiver.

    A morphism represents a transformation from source type to target type.
    All morphisms:
    - Compose sequentially via >> operator
    - Compose in parallel via @ operator (monoidal structure)
    - Can be executed with data
    - Track effects (PURE, IO, NETWORK, DATABASE, RANDOM, TIME)
    - Track resources (cost, latency)
    - Generate cache keys
    - Return IO monad for deferred execution

    Subclasses must implement:
    - execute_impl(data): The actual transformation logic

    Effect System:
        Morphisms declare their effects via the `effects` class attribute.
        Pure morphisms (effects = Effect.PURE) are referentially transparent.
        Effectful morphisms are tracked at the type level.

    Execution:
        - execute_io(data): Returns IO[T] (pure - doesn't execute)
        - execute(data): Returns T (impure - executes immediately)

    Examples:
        >>> class Double(Morphism[int, int]):
        ...     effects = Effect.PURE
        ...     def execute_impl(self, data):
        ...         return data * 2
        ...
        >>> class FetchAPI(Morphism[str, dict]):
        ...     effects = Effect.NETWORK | Effect.TIME
        ...     def execute_impl(self, url):
        ...         return requests.get(url).json()
        ...
        >>> # Pure composition (deferred)
        >>> pipeline = Double(...) >> ToString(...)
        >>> io_action = pipeline.execute_io(5)  # IO[str]
        >>>
        >>> # Impure execution
        >>> result = pipeline.execute(5)  # "10"
    """

    # Effect tracking (Layer 1.5)
    effects: Effect = Effect.PURE  # Override in subclasses

    # Resource tracking (Layer 4)
    default_cost: float = 0.0  # Override in subclasses
    default_latency: float = 0.0  # Override in subclasses (milliseconds)

    def __init__(
        self,
        name: str,
        dom: DataType,
        cod: DataType,
        cost: float | None = None,
        latency: float | None = None,
        **params: Any,
    ):
        """
        Initialize a morphism.

        Args:
            name: Morphism name (e.g., "FetchBills", "ClassifyAntiTrans")
            dom: Domain (input type)
            cod: Codomain (output type)
            cost: Resource cost (default: class default_cost)
            latency: Expected latency in ms (default: class default_latency)
            **params: Morphism-specific parameters
        """
        super().__init__(name, dom, cod)
        self.params = params
        self.cost = cost if cost is not None else self.default_cost
        self.latency = latency if latency is not None else self.default_latency

        # Execution statistics
        self._execution_count = 0
        self._cache_hits = 0

    @abstractmethod
    def execute_impl(self, data: S) -> T:
        """
        Execute the morphism on data.

        This is the core operation - must be implemented by subclasses.

        Args:
            data: Input data matching domain type

        Returns:
            Output data matching codomain type

        Note:
            This method may have side effects if effects != Effect.PURE.
            For pure composition, use execute_io() instead.
        """
        pass

    def execute_io(self, data: S) -> IO[T]:
        """
        Return an IO action that will execute this morphism.

        This is the PURE interface - it builds a description of the computation
        without actually executing it. The IO action can be composed with other
        IO actions before being run.

        Args:
            data: Input data matching domain type

        Returns:
            IO[T] that will execute the morphism when run()

        Examples:
            >>> morphism = FetchData(...)
            >>> io_action = morphism.execute_io(query)  # Pure - no execution
            >>> result = io_action.run()  # Impure - executes

            >>> # Compose multiple morphisms
            >>> pipeline = (
            ...     fetch.execute_io(query)
            ...     .flat_map(lambda data: transform.execute_io(data))
            ... )
            >>> result = pipeline.run()
        """
        def action() -> T:
            self._execution_count += 1
            return self.execute_impl(data)

        return IO(action)

    def execute(self, data: S) -> T:
        """
        Execute the morphism immediately and return the result.

        This is the IMPURE interface - it executes side effects immediately.
        Equivalent to: self.execute_io(data).run()

        Args:
            data: Input data matching the domain type

        Returns:
            Transformed data

        Raises:
            TypeError: If input doesn't match domain type expectations

        Input Format:
            The expected input format is determined by the domain type:

            - If dom.py_type is dict → pass dict
            - If dom.py_type is tuple → pass tuple
            - Otherwise → pass raw value of dom.py_type

        Examples:
            >>> # Single parameter (raw value)
            >>> UserId = DataType("UserId", int)
            >>> morphism = FetchUser("fetch", UserId, User)
            >>> result = morphism.execute(123)

            >>> # Multiple parameters (dict)
            >>> Params = DataType("Params", dict)
            >>> search = SearchUsers("search", Params, Results)
            >>> result = search.execute({"age": 25, "city": "NYC"})
        """
        # Validate input matches domain type expectations
        self._validate_input(data)
        return self.execute_io(data).run()

    def _validate_input(self, data: Any) -> None:
        """
        Validate that input data matches domain type expectations.

        Args:
            data: Input data to validate

        Raises:
            TypeError: If data doesn't match domain type
        """
        # Check if domain has py_type attribute (DataType vs raw DisCoPy Ty)
        if not hasattr(self.dom, 'py_type'):
            return  # Raw DisCoPy Ty - skip validation

        expected_type = self.dom.py_type

        # If no Python type specified, skip validation
        if expected_type is None:
            return

        # Check type match
        if not isinstance(data, expected_type):
            raise TypeError(
                f"Input type mismatch for morphism '{self.name}'\n\n"
                f"Expected: {self.dom.name} (Python type: {expected_type.__name__})\n"
                f"Got:      {type(data).__name__}\n\n"
                f"Domain type '{self.dom.name}' expects {expected_type.__name__} input.\n\n"
                f"Input format guide:\n"
                f"  - If domain is dict type → pass dict with named parameters\n"
                f"  - If domain is tuple type → pass tuple with positional parameters\n"
                f"  - Otherwise → pass raw value matching the type\n\n"
                f"Example:\n"
                f"    result = {self.name}.execute({self._format_example_input(expected_type)})"
            )

    def _format_example_input(self, expected_type: type) -> str:
        """Format an example input based on type."""
        if expected_type is dict:
            return '{"param1": value1, "param2": value2}'
        elif expected_type is tuple:
            return "(value1, value2)"
        elif expected_type is str:
            return '"example_string"'
        elif expected_type is int:
            return "42"
        elif expected_type is list:
            return "[item1, item2]"
        else:
            return f"{expected_type.__name__}(...)"

    @property
    def is_deterministic(self) -> bool:
        """
        Check if this morphism is deterministic (same input always gives same output).

        A morphism is deterministic if it does NOT have the RANDOM effect.
        Non-deterministic morphisms (like LLM calls with sampling) cannot be safely cached.

        Returns:
            True if Effect.RANDOM is NOT in effects, False otherwise

        Note:
            Subclasses can override this for special cases. For example, an LLM
            call with temperature=0 might be considered deterministic even though
            it has NETWORK effect.

        Examples:
            >>> # Pure morphism is deterministic
            >>> transform.is_deterministic  # True (Effect.PURE)
            >>>
            >>> # API call is deterministic (same URL -> same response)
            >>> api.is_deterministic  # True (Effect.NETWORK but no RANDOM)
            >>>
            >>> # LLM call is non-deterministic (sampling)
            >>> llm.is_deterministic  # False (Effect.RANDOM)
            >>>
            >>> # LLM with temperature=0 can override to be deterministic
            >>> llm_deterministic.is_deterministic  # True (overridden)
        """
        return Effect.RANDOM not in self.effects

    @property
    def is_pure(self) -> bool:
        """
        Check if this morphism is pure (has no side effects).

        Returns:
            True if effects == Effect.PURE, False otherwise

        .. deprecated:: 0.2.0
            Use `effects` attribute directly instead of `is_pure`.
            Check: `morphism.effects == Effect.PURE`
        """
        import warnings
        warnings.warn(
            "is_pure is deprecated. Use 'effects == Effect.PURE' instead.",
            DeprecationWarning,
            stacklevel=2
        )
        return self.effects == Effect.PURE

    def __call__(self, data: S) -> T:
        """Allow morphisms to be called like functions."""
        return self.execute(data)

    def __rshift__(self, other):
        """
        Compose morphisms sequentially with type checking.

        Override DisCoPy's >> operator to provide better error messages.

        Args:
            other: The morphism to compose with (on the right)

        Returns:
            Composed morphism (or DisCoPy Diagram)

        Raises:
            TypeError: If types don't match with helpful message
        """
        from .types import DataType

        # Check if we're composing with another Morphism (not DisCoPy types)
        if isinstance(other, Morphism):
            # Validate type compatibility
            if self.cod != other.dom:
                raise TypeError(
                    f"Cannot compose morphisms - type mismatch\n\n"
                    f"  {self.name}: {self.dom.name} → {self.cod.name}\n"
                    f"  {other.name}: {other.dom.name} → {other.cod.name}\n"
                    f"            {'~' * len(other.dom.name)}^\n\n"
                    f"Expected: {self.cod.name}\n"
                    f"Got:      {other.dom.name}\n\n"
                    f"The codomain (output type) of '{self.name}' must match\n"
                    f"the domain (input type) of '{other.name}'.\n\n"
                    f"Hint: You may need to insert a transform between them:\n"
                    f"    pipeline = {self.name} >> transform_{self.cod.name.lower()}_to_{other.dom.name.lower()} >> {other.name}"
                )

        # Delegate to DisCoPy's implementation
        return super().__rshift__(other)

    def cache_key(self, data: S) -> str:
        """
        Generate cache key for this morphism with given input data.

        By default, hashes morphism name, parameters, and input data.
        Override for custom cache key generation.

        Args:
            data: Input data

        Returns:
            SHA256 hash as hex string

        Warning:
            Caching should ONLY be used with deterministic morphisms.
            Non-deterministic morphisms (is_deterministic=False) should not
            be cached, as they may return different results for the same input.

            Before implementing caching, always check:
                if morphism.is_deterministic:
                    # Safe to cache
                else:
                    # DO NOT cache - will suppress non-determinism

        Note:
            LLM calls with sampling (temperature > 0) are non-deterministic
            and must not be cached. LLM calls with temperature=0 can be cached.
        """
        # Serialize params
        params_str = json.dumps(self.params, sort_keys=True, default=str)

        # Serialize data
        try:
            data_str = json.dumps(data, sort_keys=True, default=str)
        except (TypeError, ValueError):
            # Fallback to string representation
            data_str = str(data)

        # Create cache key
        key_input = f"{self.name}:{params_str}:{data_str}"
        return hashlib.sha256(key_input.encode()).hexdigest()

    def stats(self) -> dict[str, Any]:
        """
        Get execution statistics.

        Returns:
            Dictionary with stats
        """
        return {
            "name": self.name,
            "executions": self._execution_count,
            "cache_hits": self._cache_hits,
            "cost": self.cost,
            "latency": self.latency,
            "effects": self.effects,
            "is_pure": self.effects == Effect.PURE,  # Computed, not deprecated property
            "is_deterministic": Effect.RANDOM not in self.effects,
            "dom": str(self.dom),
            "cod": str(self.cod),
        }

    def __repr__(self) -> str:
        """Readable representation."""
        params_str = f"({self.params})" if self.params else ""
        pure_indicator = "⚡" if self.effects == Effect.PURE else "💫"
        return f"{pure_indicator} {self.name}{params_str}: {self.dom} → {self.cod}"

    def __eq__(self, other: object) -> bool:
        """Equality comparison for morphisms."""
        if not isinstance(other, Morphism):
            return NotImplemented
        return (
            self.name == other.name
            and self.dom == other.dom
            and self.cod == other.cod
            and self.params == other.params
        )

    def __hash__(self) -> int:
        """Hash for use in dicts/sets."""
        params_str = json.dumps(self.params, sort_keys=True, default=str)
        return hash((self.name, str(self.dom), str(self.cod), params_str))


class IdentityMorphism(Morphism[S, S]):
    """
    Identity morphism - returns input unchanged.

    Satisfies: f >> id = id >> f = f

    Examples:
        >>> User = DataType("User")
        >>> id_user = IdentityMorphism(User)
        >>> id_user.execute({"name": "Alice"})  # {"name": "Alice"}
    """

    effects = Effect.PURE  # Identity is pure
    default_cost = 0.0  # Zero cost - identity is mathematically free
    default_latency = 0.0  # Zero latency

    def __init__(self, type: DataType):
        """
        Create identity morphism for a type.

        Args:
            type: The type to create identity for
        """
        super().__init__(f"id_{type.name}", type, type)

    def execute_impl(self, data: S) -> S:
        """Return data unchanged."""
        return data


def identity(type: DataType) -> IdentityMorphism:
    """
    Create an identity morphism for a type.

    Convenience function.

    Args:
        type: The type

    Returns:
        Identity morphism

    Examples:
        >>> User = DataType("User")
        >>> id = identity(User)
    """
    return IdentityMorphism(type)
