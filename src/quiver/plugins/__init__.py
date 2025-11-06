"""
Plugin system for Quiver.

Enables extending Quiver with new morphism types, backends, and caching strategies
through a standardized plugin interface.

Quick Start:
    >>> from quiver.plugins import discover_plugins, list_plugins
    >>>
    >>> # Auto-discover all installed plugins
    >>> discover_plugins()
    >>>
    >>> # See what's available
    >>> print(list_plugins())
    ['postgres', 'rest', 'graphql']

Plugin Development:
    >>> from quiver.plugins import QuiverPlugin, register_plugin
    >>>
    >>> class MyPlugin(QuiverPlugin):
    ...     @property
    ...     def plugin_name(self) -> str:
    ...         return "my-plugin"
    ...     # ... implement other methods
    >>>
    >>> # Register for testing
    >>> register_plugin(MyPlugin())
"""

from .base import QuiverPlugin
from .errors import (
    PluginDependencyError,
    PluginError,
    PluginLoadError,
    PluginNotFoundError,
    PluginVersionError,
)
from .registry import (
    discover_plugins,
    get_morphism_type,
    get_plugin_info,
    list_plugins,
    register_plugin,
    registry,
)

__all__ = [
    # Base class
    "QuiverPlugin",
    # Registry functions
    "discover_plugins",
    "register_plugin",
    "list_plugins",
    "get_morphism_type",
    "get_plugin_info",
    "registry",
    # Exceptions
    "PluginError",
    "PluginVersionError",
    "PluginLoadError",
    "PluginNotFoundError",
    "PluginDependencyError",
]
