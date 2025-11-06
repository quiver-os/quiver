"""
Conditional morphisms for Quiver.

Enables branching logic in compositional pipelines while maintaining
type safety and effect tracking.

Based on coproduct elimination from category theory - the categorical
way to express "if/then/else" logic.
"""

from __future__ import annotations

from typing import Callable, Generic, TypeVar

from ..core import Morphism
from ..core.types import DataType
from ..effects import Effect, IO

# Type variables
T = TypeVar("T")  # Input type
U = TypeVar("U")  # Output type (same for both branches)


class Branch(Morphism[T, U]):
    """
    Conditional morphism: routes data to different morphisms based on a predicate.

    This is the categorical coproduct eliminator - given a predicate that
    partitions the input type, route to appropriate morphism.

    Type signature: Branch[T, U] where both branches are T → U

    Effect tracking: Branch inherits the union of effects from both branches.
    If either branch has an effect, the Branch has that effect.

    Examples:
        >>> # Route ambiguous bill classifications to deep analysis
        >>> def is_ambiguous(c: Classification) -> bool:
        ...     return c.label == "ambiguous"
        >>>
        >>> deep_analysis = fetch_pdf >> parse >> llm_deep_classify
        >>> pass_through = identity(Classification)
        >>>
        >>> route = Branch(
        ...     condition=is_ambiguous,
        ...     then_morphism=deep_analysis,
        ...     else_morphism=pass_through
        ... )
        >>>
        >>> # Compose in pipeline
        >>> pipeline = classify_title >> route >> store
        >>>
        >>> # Effect tracking
        >>> assert route.effects == deep_analysis.effects | pass_through.effects

    Category Theory:
        Branch is the coproduct elimination morphism (case analysis).
        In category theory notation:

        Given f: A → C and g: B → C, and a way to partition T into A+B,
        Branch gives us [f, g]: A+B → C

        In Quiver, the partition is implicit in the condition predicate.

    Type Safety:
        Both branches MUST have the same output type U.
        This ensures the Branch morphism has a well-defined codomain.

    Purity:
        Branch itself is pure - it just routes based on the condition.
        But it inherits effects from its branches.
    """

    def __init__(
        self,
        condition: Callable[[T], bool],
        then_morphism: Morphism[T, U],
        else_morphism: Morphism[T, U],
        name: str | None = None,
    ):
        """
        Create a conditional branch morphism.

        Args:
            condition: Predicate function that determines which branch to take.
                       Must be pure (no side effects).
            then_morphism: Morphism to execute if condition is True
            else_morphism: Morphism to execute if condition is False
            name: Optional custom name (default: "branch")

        Type Requirements:
            - then_morphism and else_morphism must have same domain and codomain
            - condition must be callable: T → bool

        Effect Tracking:
            The Branch morphism has the union of effects from both branches:
            branch.effects = then_morphism.effects | else_morphism.effects

        Raises:
            ValueError: If then_morphism and else_morphism have different types
        """
        # Type checking
        if then_morphism.dom != else_morphism.dom:
            raise ValueError(
                f"Branch morphisms must have same domain. "
                f"Got then={then_morphism.dom}, else={else_morphism.dom}"
            )

        if then_morphism.cod != else_morphism.cod:
            raise ValueError(
                f"Branch morphisms must have same codomain. "
                f"Got then={then_morphism.cod}, else={else_morphism.cod}"
            )

        # Use "branch" as default name
        branch_name = name or "branch"

        # Initialize with shared domain/codomain
        super().__init__(
            name=branch_name,
            dom=then_morphism.dom,
            cod=then_morphism.cod,
        )

        self.condition = condition
        self.then_morphism = then_morphism
        self.else_morphism = else_morphism

        # Effect tracking: union of both branches
        # If either branch has an effect, the Branch has that effect
        self.effects = then_morphism.effects | else_morphism.effects

        # Cost/latency: we don't know which branch will be taken,
        # so use max to be conservative
        self.cost = max(then_morphism.cost, else_morphism.cost)
        self.latency = max(then_morphism.latency, else_morphism.latency)

    def execute_impl(self, data: T) -> U:
        """
        Execute the appropriate branch based on the condition.

        Args:
            data: Input data

        Returns:
            Output from either then_morphism or else_morphism

        Note:
            The condition is evaluated immediately (not deferred).
            The chosen morphism is then executed via execute().
        """
        if self.condition(data):
            return self.then_morphism.execute(data)
        else:
            return self.else_morphism.execute(data)

    def execute_io(self, data: T) -> IO[U]:
        """
        Return an IO action that will execute the appropriate branch.

        This is the pure interface - evaluates the condition but defers
        the morphism execution.

        Args:
            data: Input data

        Returns:
            IO[U] that will execute the chosen branch when run()

        Note:
            This implementation evaluates the condition immediately to decide
            which IO action to return. For fully deferred evaluation, we'd need
            a different approach (e.g., IO that contains the branching logic).
        """
        # Evaluate condition (pure function, so safe to call immediately)
        if self.condition(data):
            return self.then_morphism.execute_io(data)
        else:
            return self.else_morphism.execute_io(data)

    def __repr__(self) -> str:
        """Readable representation."""
        return (
            f"Branch({self.then_morphism.name} | {self.else_morphism.name}): "
            f"{self.dom} → {self.cod}"
        )


def branch(
    condition: Callable[[T], bool],
    then_morphism: Morphism[T, U],
    else_morphism: Morphism[T, U],
) -> Branch[T, U]:
    """
    Convenience function to create a Branch morphism.

    Args:
        condition: Predicate to determine which branch
        then_morphism: Morphism if condition is True
        else_morphism: Morphism if condition is False

    Returns:
        Branch morphism

    Examples:
        >>> route = branch(
        ...     condition=lambda x: x > 10,
        ...     then_morphism=big_handler,
        ...     else_morphism=small_handler
        ... )
    """
    return Branch(condition, then_morphism, else_morphism)


# Alternative syntax using a dict of cases (switch/case style)
class Switch(Morphism[T, U]):
    """
    Multi-way branch morphism: route data based on a selector function.

    This is like a switch/case statement - map input to a key,
    then execute the corresponding morphism.

    Examples:
        >>> def get_label(c: Classification) -> str:
        ...     return c.label
        >>>
        >>> route = Switch(
        ...     selector=get_label,
        ...     cases={
        ...         "anti-trans": alert_activists,
        ...         "not-anti-trans": archive,
        ...         "ambiguous": deep_analysis
        ...     },
        ...     default=archive
        ... )
    """

    def __init__(
        self,
        selector: Callable[[T], str],
        cases: dict[str, Morphism[T, U]],
        default: Morphism[T, U],
        name: str | None = None,
    ):
        """
        Create a switch/case morphism.

        Args:
            selector: Function that maps input to a case key
            cases: Dictionary mapping keys to morphisms
            default: Morphism to use if key not in cases
            name: Optional custom name (default: "switch")

        Raises:
            ValueError: If morphisms have incompatible types
        """
        # Type checking - all morphisms must have same domain/codomain
        all_morphisms = list(cases.values()) + [default]

        if not all_morphisms:
            raise ValueError("Switch requires at least a default morphism")

        first = all_morphisms[0]
        for m in all_morphisms[1:]:
            if m.dom != first.dom or m.cod != first.cod:
                raise ValueError(
                    f"All switch cases must have same types. "
                    f"Expected {first.dom} → {first.cod}, got {m.dom} → {m.cod}"
                )

        switch_name = name or "switch"

        super().__init__(
            name=switch_name,
            dom=first.dom,
            cod=first.cod,
        )

        self.selector = selector
        self.cases = cases
        self.default = default

        # Effect tracking: union of all branches
        self.effects = Effect.PURE
        for morphism in all_morphisms:
            self.effects |= morphism.effects

        # Cost/latency: max across all branches
        self.cost = max(m.cost for m in all_morphisms)
        self.latency = max(m.latency for m in all_morphisms)

    def execute_impl(self, data: T) -> U:
        """Execute the case corresponding to selector(data)."""
        key = self.selector(data)
        morphism = self.cases.get(key, self.default)
        return morphism.execute(data)

    def execute_io(self, data: T) -> IO[U]:
        """Return IO action for the selected case."""
        key = self.selector(data)
        morphism = self.cases.get(key, self.default)
        return morphism.execute_io(data)

    def __repr__(self) -> str:
        """Readable representation."""
        case_names = ", ".join(self.cases.keys())
        return f"Switch([{case_names}], default={self.default.name}): {self.dom} → {self.cod}"


def switch(
    selector: Callable[[T], str],
    cases: dict[str, Morphism[T, U]],
    default: Morphism[T, U],
) -> Switch[T, U]:
    """
    Convenience function to create a Switch morphism.

    Args:
        selector: Function to select case
        cases: Dictionary of case morphisms
        default: Default morphism

    Returns:
        Switch morphism

    Examples:
        >>> route = switch(
        ...     selector=lambda x: x.category,
        ...     cases={
        ...         "urgent": fast_handler,
        ...         "normal": normal_handler
        ...     },
        ...     default=slow_handler
        ... )
    """
    return Switch(selector, cases, default)
