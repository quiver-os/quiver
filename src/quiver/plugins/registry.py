"""
Plugin registry for discovering and managing Quiver plugins.

The registry:
- Discovers plugins via entry points (automatic)
- Supports manual registration (for testing/development)
- Validates plugin versions against Quiver version
- Provides access to morphism types and backends from plugins
"""

import importlib.metadata
import logging
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Type

from packaging import version

if TYPE_CHECKING:
    from quiver.core import Morphism

from .base import QuiverPlugin
from .errors import PluginDependencyError, PluginLoadError, PluginVersionError

logger = logging.getLogger(__name__)


class PluginRegistry:
    """
    Central registry for Quiver plugins.

    Singleton pattern ensures only one registry exists.
    Plugins are discovered via Python entry points or registered manually.

    Examples:
        >>> from quiver.plugins import registry
        >>>
        >>> # Discover all installed plugins
        >>> registry.discover_plugins()
        >>>
        >>> # List available plugins
        >>> print(registry.list_plugins())
        ['postgres', 'graphql', 'rest']
        >>>
        >>> # Get a morphism type from any plugin
        >>> PostgresQuery = registry.get_morphism_type("PostgresQuery")
    """

    _instance: Optional["PluginRegistry"] = None

    def __new__(cls) -> "PluginRegistry":
        """Ensure singleton instance."""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._plugins: Dict[str, QuiverPlugin] = {}
            cls._instance._loaded = False
        return cls._instance

    def discover_plugins(self, force: bool = False) -> None:
        """
        Discover and load plugins via entry points.

        Scans for plugins registered under the 'quiver.plugins' entry point group.
        Plugins are automatically loaded and registered.

        Args:
            force: If True, rediscover even if already loaded

        Raises:
            PluginLoadError: If a plugin fails to load
        """
        if self._loaded and not force:
            return

        logger.info("Discovering Quiver plugins...")

        # Discover via entry points
        try:
            entry_points = importlib.metadata.entry_points()

            # Get quiver.plugins group (Python 3.10+ vs 3.9 compatibility)
            if hasattr(entry_points, "select"):
                # Python 3.10+
                plugins = entry_points.select(group="quiver.plugins")
            else:
                # Python 3.9
                plugins = entry_points.get("quiver.plugins", [])

            for entry_point in plugins:
                try:
                    plugin_class = entry_point.load()
                    plugin = plugin_class()
                    self.register(plugin)
                    logger.info(
                        f"✓ Loaded plugin: {plugin.plugin_name} v{plugin.plugin_version}"
                    )
                except Exception as e:
                    logger.warning(
                        f"✗ Failed to load plugin '{entry_point.name}': {e}"
                    )
                    # Don't raise - allow other plugins to load

        except Exception as e:
            logger.error(f"Error during plugin discovery: {e}")

        self._loaded = True
        logger.info(f"Plugin discovery complete. Loaded {len(self._plugins)} plugins.")

    def register(self, plugin: QuiverPlugin) -> None:
        """
        Register a plugin with version checking.

        Args:
            plugin: Plugin instance to register

        Raises:
            PluginVersionError: If plugin version is incompatible
            PluginDependencyError: If plugin dependencies are missing
        """
        # Import here to avoid circular dependency
        import quiver

        # Check if already registered
        if plugin.plugin_name in self._plugins:
            logger.warning(
                f"Plugin '{plugin.plugin_name}' already registered, replacing"
            )

        # Verify version compatibility
        self._check_version_compatibility(plugin, quiver.__version__)

        # Check dependencies (best effort)
        self._check_dependencies(plugin)

        # Call on_load hook
        try:
            plugin.on_load()
        except Exception as e:
            raise PluginLoadError(
                f"Plugin '{plugin.plugin_name}' failed during on_load(): {e}"
            ) from e

        # Register
        self._plugins[plugin.plugin_name] = plugin
        logger.debug(f"Registered plugin: {plugin.plugin_name} v{plugin.plugin_version}")

    def _check_version_compatibility(self, plugin: QuiverPlugin, quiver_version: str) -> None:
        """
        Check if plugin is compatible with current Quiver version.

        Args:
            plugin: Plugin to check
            quiver_version: Current Quiver version

        Raises:
            PluginVersionError: If versions are incompatible
        """
        current_version = version.parse(quiver_version)
        min_version = version.parse(plugin.min_quiver_version)

        # Check minimum version
        if current_version < min_version:
            raise PluginVersionError(
                f"Plugin '{plugin.plugin_name}' requires Quiver >= {plugin.min_quiver_version}, "
                f"but you have {quiver_version}.\n"
                f"Please upgrade Quiver: pip install --upgrade quiver"
            )

        # Check maximum version (warning only)
        if plugin.max_quiver_version is not None:
            max_version = version.parse(plugin.max_quiver_version)
            if current_version >= max_version:
                logger.warning(
                    f"⚠️  Plugin '{plugin.plugin_name}' is tested up to Quiver {plugin.max_quiver_version}, "
                    f"but you have {quiver_version}. "
                    f"The plugin may not work correctly. Consider updating the plugin."
                )

    def _check_dependencies(self, plugin: QuiverPlugin) -> None:
        """
        Check if plugin dependencies are available.

        This is best-effort - we can't enforce versions, just check imports.

        Args:
            plugin: Plugin to check

        Raises:
            PluginDependencyError: If critical dependencies are missing
        """
        dependencies = plugin.get_dependencies()
        if not dependencies:
            return

        missing = []
        for dep in dependencies:
            # Extract package name (ignore version specifiers)
            package_name = dep.split(">=")[0].split("==")[0].split("<")[0].strip()

            try:
                __import__(package_name)
            except ImportError:
                missing.append(dep)

        if missing:
            raise PluginDependencyError(
                f"Plugin '{plugin.plugin_name}' requires missing dependencies: {', '.join(missing)}\n"
                f"Install them with: pip install {' '.join(missing)}"
            )

    def unregister(self, plugin_name: str) -> None:
        """
        Unregister a plugin.

        Args:
            plugin_name: Name of plugin to unregister
        """
        if plugin_name in self._plugins:
            plugin = self._plugins[plugin_name]
            try:
                plugin.on_unload()
            except Exception as e:
                logger.warning(f"Error during plugin unload: {e}")

            del self._plugins[plugin_name]
            logger.info(f"Unregistered plugin: {plugin_name}")

    def get_plugin(self, name: str) -> Optional[QuiverPlugin]:
        """
        Get a plugin by name.

        Args:
            name: Plugin name

        Returns:
            Plugin instance or None if not found
        """
        return self._plugins.get(name)

    def list_plugins(self) -> List[str]:
        """
        List all registered plugin names.

        Returns:
            List of plugin names
        """
        return list(self._plugins.keys())

    def get_morphism_type(self, name: str) -> Optional[Type["Morphism"]]:
        """
        Get a morphism type by name from any plugin.

        Searches all registered plugins for the morphism type.

        Args:
            name: Morphism class name (e.g., "PostgresQuery")

        Returns:
            Morphism class or None if not found

        Examples:
            >>> PostgresQuery = registry.get_morphism_type("PostgresQuery")
            >>> if PostgresQuery:
            ...     query = PostgresQuery("fetch", Query, Result, query="SELECT * FROM users")
        """
        for plugin in self._plugins.values():
            morphisms = plugin.get_morphism_types()
            if name in morphisms:
                return morphisms[name]
        return None

    def get_all_morphism_types(self) -> Dict[str, Type["Morphism"]]:
        """
        Get all morphism types from all plugins.

        Returns:
            Dict mapping morphism names to classes from all plugins
        """
        result: Dict[str, Type["Morphism"]] = {}
        for plugin in self._plugins.values():
            result.update(plugin.get_morphism_types())
        return result

    def get_backend(self, name: str) -> Optional[Type[Any]]:
        """
        Get a backend implementation by name.

        Args:
            name: Backend name (e.g., "postgres", "redis")

        Returns:
            Backend class or None if not found
        """
        for plugin in self._plugins.values():
            backends = plugin.get_backend_types()
            if name in backends:
                return backends[name]
        return None

    def get_cache_backend(self, name: str) -> Optional[Type[Any]]:
        """
        Get a cache backend by name.

        Args:
            name: Cache backend name (e.g., "redis", "memcached")

        Returns:
            Cache backend class or None if not found
        """
        for plugin in self._plugins.values():
            cache_backends = plugin.get_cache_backends()
            if name in cache_backends:
                return cache_backends[name]
        return None

    def get_plugin_info(self) -> List[Dict[str, Any]]:
        """
        Get information about all registered plugins.

        Returns:
            List of dicts with plugin metadata
        """
        info = []
        for plugin in self._plugins.values():
            info.append(
                {
                    "name": plugin.plugin_name,
                    "version": plugin.plugin_version,
                    "min_quiver": plugin.min_quiver_version,
                    "max_quiver": plugin.max_quiver_version,
                    "morphisms": list(plugin.get_morphism_types().keys()),
                    "backends": list(plugin.get_backend_types().keys()),
                    "cache_backends": list(plugin.get_cache_backends().keys()),
                }
            )
        return info


# Global registry singleton
registry = PluginRegistry()


# Convenience functions for common operations


def discover_plugins(force: bool = False) -> None:
    """
    Discover and load all plugins.

    Args:
        force: If True, rediscover even if already loaded

    Examples:
        >>> from quiver.plugins import discover_plugins
        >>> discover_plugins()
    """
    registry.discover_plugins(force=force)


def register_plugin(plugin: QuiverPlugin) -> None:
    """
    Manually register a plugin.

    Useful for testing or custom plugins not installed via pip.

    Args:
        plugin: Plugin instance to register

    Examples:
        >>> from quiver.plugins import register_plugin
        >>> register_plugin(MyCustomPlugin())
    """
    registry.register(plugin)


def get_morphism_type(name: str) -> Optional[Type["Morphism"]]:
    """
    Get a morphism type by name.

    Args:
        name: Morphism class name

    Returns:
        Morphism class or None

    Examples:
        >>> from quiver.plugins import get_morphism_type
        >>> PostgresQuery = get_morphism_type("PostgresQuery")
    """
    return registry.get_morphism_type(name)


def list_plugins() -> List[str]:
    """
    List all registered plugins.

    Returns:
        List of plugin names

    Examples:
        >>> from quiver.plugins import list_plugins
        >>> print(list_plugins())
        ['postgres', 'rest', 'graphql']
    """
    return registry.list_plugins()


def get_plugin_info() -> List[Dict[str, Any]]:
    """
    Get detailed information about all plugins.

    Returns:
        List of plugin metadata dicts

    Examples:
        >>> from quiver.plugins import get_plugin_info
        >>> for plugin in get_plugin_info():
        ...     print(f"{plugin['name']} v{plugin['version']}")
    """
    return registry.get_plugin_info()
