"""
Custom exceptions for the plugin system.
"""


class PluginError(Exception):
    """Base exception for plugin-related errors."""

    pass


class PluginVersionError(PluginError):
    """Raised when plugin version is incompatible with Quiver version."""

    pass


class PluginLoadError(PluginError):
    """Raised when a plugin fails to load."""

    pass


class PluginNotFoundError(PluginError):
    """Raised when a requested plugin is not found."""

    pass


class PluginDependencyError(PluginError):
    """Raised when a plugin's dependencies are not satisfied."""

    pass
