"""
Base plugin interface for Quiver.

All plugins must inherit from QuiverPlugin and implement required methods.
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any, Dict, List, Type

if TYPE_CHECKING:
    from quiver.core import Morphism


class QuiverPlugin(ABC):
    """
    Abstract base class for all Quiver plugins.

    Plugins extend Quiver with new morphism types, backends, and caching strategies.

    Example:
        >>> class MyPlugin(QuiverPlugin):
        ...     @property
        ...     def plugin_name(self) -> str:
        ...         return "my-plugin"
        ...
        ...     @property
        ...     def plugin_version(self) -> str:
        ...         return "0.1.0"
        ...
        ...     @property
        ...     def min_quiver_version(self) -> str:
        ...         return "0.1.0"
        ...
        ...     @property
        ...     def max_quiver_version(self) -> str | None:
        ...         return "0.2.0"
        ...
        ...     def get_morphism_types(self) -> Dict[str, Type["Morphism"]]:
        ...         return {"CustomMorphism": CustomMorphism}
        ...
        ...     def get_backend_types(self) -> Dict[str, Type[Any]]:
        ...         return {}
    """

    @property
    @abstractmethod
    def plugin_name(self) -> str:
        """
        Unique plugin identifier.

        Should be lowercase, hyphen-separated (e.g., 'postgres', 'graphql', 'my-plugin').

        Returns:
            Plugin name
        """
        pass

    @property
    @abstractmethod
    def plugin_version(self) -> str:
        """
        Plugin version following semantic versioning.

        Returns:
            Version string (e.g., "0.1.0", "1.2.3")
        """
        pass

    @property
    @abstractmethod
    def min_quiver_version(self) -> str:
        """
        Minimum compatible Quiver version.

        The plugin will refuse to load if Quiver version is lower.

        Returns:
            Minimum version string (e.g., "0.1.0")
        """
        pass

    @property
    def max_quiver_version(self) -> str | None:
        """
        Maximum compatible Quiver version (exclusive).

        If None, no upper bound (plugin claims to work with all future versions).
        If set, a warning is issued if Quiver version is >= this value.

        Returns:
            Maximum version string or None (e.g., "0.2.0" or None)
        """
        return None

    @abstractmethod
    def get_morphism_types(self) -> Dict[str, Type["Morphism"]]:
        """
        Get morphism types provided by this plugin.

        Returns:
            Dict mapping morphism class names to classes
            Example: {"PostgresQuery": PostgresQueryMorphism, "PostgresInsert": ...}
        """
        pass

    @abstractmethod
    def get_backend_types(self) -> Dict[str, Type[Any]]:
        """
        Get backend implementations provided by this plugin.

        Returns:
            Dict mapping backend names to classes
            Example: {"postgres": PostgresBackend}
        """
        pass

    def get_cache_backends(self) -> Dict[str, Type[Any]]:
        """
        Get cache backend implementations provided by this plugin.

        Returns:
            Dict mapping cache backend names to classes
            Example: {"redis": RedisCache}
        """
        return {}

    def get_dependencies(self) -> List[str]:
        """
        Declare required dependencies for better error messages.

        Not enforced by Quiver (pip/uv handles that), but allows
        plugins to provide helpful import errors.

        Returns:
            List of package names (e.g., ["psycopg2-binary>=2.9.0"])
        """
        return []

    def on_load(self) -> None:
        """
        Hook called when plugin is loaded.

        Use for initialization, logging, or validation.
        """
        pass

    def on_unload(self) -> None:
        """
        Hook called when plugin is unloaded.

        Use for cleanup.
        """
        pass

    def __repr__(self) -> str:
        """String representation."""
        return f"<{self.__class__.__name__}: {self.plugin_name} v{self.plugin_version}>"
