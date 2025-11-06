"""
Rewrite rule infrastructure for query optimization.

A rewrite rule is a pattern that can be applied to transform morphisms
into more efficient equivalent forms.
"""

from abc import ABC, abstractmethod
from typing import Optional, List
from quiver.core.morphism import Morphism
from quiver.bicategorical.two_morphism import TwoMorphism


class RewriteRule(ABC):
    """
    Abstract base class for rewrite rules.

    A rewrite rule identifies patterns in morphism compositions and
    provides a transformation to a more efficient equivalent.

    Subclasses must implement:
    - matches(): Check if the rule applies to a morphism
    - apply(): Apply the transformation

    Example:
        >>> class MyRule(RewriteRule):
        ...     def matches(self, morphism):
        ...         # Check if pattern matches
        ...         return isinstance(morphism, SomePattern)
        ...
        ...     def apply(self, morphism):
        ...         # Return optimized version
        ...         return optimized_morphism
    """

    def __init__(
        self,
        name: str,
        description: str,
        preserve_semantics: bool = True,
        priority: int = 0,
    ):
        """
        Initialize a rewrite rule.

        Args:
            name: Rule name (e.g., "filter_fusion")
            description: Human-readable description
            preserve_semantics: Whether the rewrite preserves semantics
            priority: Higher priority rules are tried first (default 0)
        """
        self.name = name
        self.description = description
        self.preserve_semantics = preserve_semantics
        self.priority = priority

    @abstractmethod
    def matches(self, morphism: Morphism) -> bool:
        """
        Check if this rule can be applied to the given morphism.

        Args:
            morphism: The morphism to check

        Returns:
            True if the rule applies, False otherwise
        """
        pass

    @abstractmethod
    def apply(self, morphism: Morphism) -> Morphism:
        """
        Apply the rewrite rule to transform the morphism.

        Args:
            morphism: The morphism to transform

        Returns:
            The transformed morphism

        Raises:
            ValueError: If the rule doesn't match (check with matches() first)
        """
        pass

    def rewrite(self, morphism: Morphism) -> Optional[TwoMorphism]:
        """
        Try to rewrite the morphism, returning a 2-morphism if successful.

        This is the main entry point for applying a rule.

        Args:
            morphism: The morphism to rewrite

        Returns:
            TwoMorphism f ⇒ g if rewrite succeeds, None otherwise
        """
        if not self.matches(morphism):
            return None

        try:
            rewritten = self.apply(morphism)

            # Calculate improvement (cost reduction)
            # Use get_total_cost for proper cost calculation (handles diagrams)
            from quiver.core.utils import get_total_cost
            improvement = get_total_cost(morphism) - get_total_cost(rewritten)

            return TwoMorphism(
                source=morphism,
                target=rewritten,
                name=self.name,
                preserve_semantics=self.preserve_semantics,
                improvement=improvement,
                metadata={"rule": self.name, "description": self.description},
            )
        except Exception as e:
            # Rewrite failed, return None
            return None

    def __repr__(self) -> str:
        """String representation."""
        return f"{self.name}: {self.description}"


class RewriteRuleRegistry:
    """
    Registry for managing rewrite rules.

    Maintains a collection of rewrite rules that can be applied during
    optimization.
    """

    def __init__(self):
        """Initialize an empty registry."""
        self._rules: List[RewriteRule] = []

    def register(self, rule: RewriteRule) -> None:
        """
        Register a rewrite rule.

        Args:
            rule: The rule to register
        """
        # Check if rule with this name already exists
        for existing in self._rules:
            if existing.name == rule.name:
                raise ValueError(f"Rule with name '{rule.name}' already registered")

        self._rules.append(rule)
        # Sort by priority (higher first)
        self._rules.sort(key=lambda r: r.priority, reverse=True)

    def unregister(self, name: str) -> bool:
        """
        Unregister a rule by name.

        Args:
            name: Name of the rule to remove

        Returns:
            True if rule was found and removed, False otherwise
        """
        for i, rule in enumerate(self._rules):
            if rule.name == name:
                self._rules.pop(i)
                return True
        return False

    def get_rule(self, name: str) -> Optional[RewriteRule]:
        """
        Get a rule by name.

        Args:
            name: Name of the rule

        Returns:
            The rule if found, None otherwise
        """
        for rule in self._rules:
            if rule.name == name:
                return rule
        return None

    def list_rules(self) -> List[RewriteRule]:
        """
        Get all registered rules.

        Returns:
            List of rules, sorted by priority
        """
        return self._rules.copy()

    def find_applicable_rules(self, morphism: Morphism) -> List[RewriteRule]:
        """
        Find all rules that apply to the given morphism.

        Args:
            morphism: The morphism to check

        Returns:
            List of applicable rules, sorted by priority
        """
        return [rule for rule in self._rules if rule.matches(morphism)]

    def apply_first(self, morphism: Morphism) -> Optional[TwoMorphism]:
        """
        Apply the first applicable rule to the morphism.

        Tries rules in priority order.

        Args:
            morphism: The morphism to rewrite

        Returns:
            2-morphism if any rule applies, None otherwise
        """
        for rule in self._rules:
            two_morphism = rule.rewrite(morphism)
            if two_morphism is not None:
                return two_morphism
        return None

    def apply_all(self, morphism: Morphism) -> List[TwoMorphism]:
        """
        Apply all applicable rules to the morphism.

        Args:
            morphism: The morphism to rewrite

        Returns:
            List of all possible rewrites
        """
        rewrites = []
        for rule in self._rules:
            two_morphism = rule.rewrite(morphism)
            if two_morphism is not None:
                rewrites.append(two_morphism)
        return rewrites

    def __len__(self) -> int:
        """Number of registered rules."""
        return len(self._rules)

    def __repr__(self) -> str:
        """String representation."""
        return f"RewriteRuleRegistry({len(self._rules)} rules)"


# Global registry instance
_global_registry = RewriteRuleRegistry()


def register_rewrite(rule: RewriteRule) -> None:
    """
    Register a rewrite rule in the global registry.

    Args:
        rule: The rule to register

    Example:
        >>> rule = MyCustomRule()
        >>> register_rewrite(rule)
    """
    _global_registry.register(rule)


def get_global_registry() -> RewriteRuleRegistry:
    """
    Get the global rewrite rule registry.

    Returns:
        The global registry instance
    """
    return _global_registry
