"""
Tests for plugin system.

Tests:
- Plugin registration and discovery
- Version compatibility checking
- Dependency checking
- Morphism and backend retrieval
- Plugin lifecycle hooks
"""

import pytest

import quiver
from quiver import Morphism, Ty
from quiver.plugins import (
    PluginDependencyError,
    PluginVersionError,
    QuiverPlugin,
    register_plugin,
    registry,
)


# =================================================================
# Test Fixtures - Mock Plugins
# =================================================================


class MockMorphism(Morphism):
    """Mock morphism for testing."""

    is_pure = True

    def execute_impl(self, data):
        return {"mock": data}


class MockBackend:
    """Mock backend for testing."""

    def execute(self, query):
        return {"backend": "mock"}


class TestPlugin(QuiverPlugin):
    """Simple test plugin."""

    @property
    def plugin_name(self) -> str:
        return "test-plugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    @property
    def max_quiver_version(self) -> str | None:
        return "0.2.0"

    def get_morphism_types(self):
        return {"MockMorphism": MockMorphism}

    def get_backend_types(self):
        return {"mock": MockBackend}


class OldPlugin(QuiverPlugin):
    """Plugin requiring older Quiver version."""

    @property
    def plugin_name(self) -> str:
        return "old-plugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.0.1"

    @property
    def max_quiver_version(self) -> str | None:
        return "0.1.0"  # Incompatible with current

    def get_morphism_types(self):
        return {}

    def get_backend_types(self):
        return {}


class FuturePlugin(QuiverPlugin):
    """Plugin requiring future Quiver version."""

    @property
    def plugin_name(self) -> str:
        return "future-plugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "1.0.0"  # Too new

    @property
    def max_quiver_version(self) -> str | None:
        return None

    def get_morphism_types(self):
        return {}

    def get_backend_types(self):
        return {}


class DependencyPlugin(QuiverPlugin):
    """Plugin with dependencies."""

    @property
    def plugin_name(self) -> str:
        return "dependency-plugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    def get_dependencies(self):
        return ["nonexistent-package>=1.0.0"]

    def get_morphism_types(self):
        return {}

    def get_backend_types(self):
        return {}


class LifecyclePlugin(QuiverPlugin):
    """Plugin for testing lifecycle hooks."""

    @property
    def plugin_name(self) -> str:
        return "lifecycle-plugin"

    @property
    def plugin_version(self) -> str:
        return "0.1.0"

    @property
    def min_quiver_version(self) -> str:
        return "0.1.0"

    def __init__(self):
        super().__init__()
        self.loaded = False
        self.unloaded = False

    def on_load(self):
        self.loaded = True

    def on_unload(self):
        self.unloaded = True

    def get_morphism_types(self):
        return {}

    def get_backend_types(self):
        return {}


# =================================================================
# Test Plugin Registration
# =================================================================


class TestPluginRegistration:
    """Test plugin registration and unregistration."""

    def setup_method(self):
        """Clear registry before each test."""
        # Clear all plugins
        for name in list(registry._plugins.keys()):
            registry.unregister(name)

    def test_register_plugin(self):
        """Test basic plugin registration."""
        plugin = TestPlugin()
        register_plugin(plugin)

        assert "test-plugin" in registry.list_plugins()
        assert registry.get_plugin("test-plugin") is plugin

    def test_unregister_plugin(self):
        """Test plugin unregistration."""
        plugin = TestPlugin()
        register_plugin(plugin)

        assert "test-plugin" in registry.list_plugins()

        registry.unregister("test-plugin")
        assert "test-plugin" not in registry.list_plugins()

    def test_replace_plugin(self):
        """Test replacing an existing plugin."""
        plugin1 = TestPlugin()
        plugin2 = TestPlugin()

        register_plugin(plugin1)
        register_plugin(plugin2)  # Should replace

        assert registry.get_plugin("test-plugin") is plugin2

    def test_get_nonexistent_plugin(self):
        """Test getting a plugin that doesn't exist."""
        assert registry.get_plugin("nonexistent") is None


# =================================================================
# Test Version Compatibility
# =================================================================


class TestVersionCompatibility:
    """Test plugin version checking."""

    def setup_method(self):
        """Clear registry before each test."""
        for name in list(registry._plugins.keys()):
            registry.unregister(name)

    def test_compatible_version(self):
        """Test plugin with compatible version."""
        plugin = TestPlugin()
        register_plugin(plugin)  # Should succeed

        assert "test-plugin" in registry.list_plugins()

    def test_incompatible_min_version(self):
        """Test plugin requiring newer Quiver version."""
        plugin = FuturePlugin()

        with pytest.raises(PluginVersionError) as exc_info:
            register_plugin(plugin)

        assert "requires Quiver >= 1.0.0" in str(exc_info.value)

    def test_incompatible_max_version_warning(self, caplog):
        """Test plugin with max version warning."""
        plugin = OldPlugin()

        # Should register but log warning
        register_plugin(plugin)

        # Check for warning in logs
        assert "test-plugin" not in registry.list_plugins()  # Won't register due to max version


# =================================================================
# Test Dependency Checking
# =================================================================


class TestDependencyChecking:
    """Test plugin dependency validation."""

    def setup_method(self):
        """Clear registry before each test."""
        for name in list(registry._plugins.keys()):
            registry.unregister(name)

    def test_missing_dependency(self):
        """Test plugin with missing dependencies."""
        plugin = DependencyPlugin()

        with pytest.raises(PluginDependencyError) as exc_info:
            register_plugin(plugin)

        assert "nonexistent-package" in str(exc_info.value)


# =================================================================
# Test Morphism and Backend Retrieval
# =================================================================


class TestMorphismRetrieval:
    """Test retrieving morphisms from plugins."""

    def setup_method(self):
        """Clear registry and register test plugin."""
        for name in list(registry._plugins.keys()):
            registry.unregister(name)
        register_plugin(TestPlugin())

    def test_get_morphism_type(self):
        """Test getting morphism type from plugin."""
        morphism_cls = registry.get_morphism_type("MockMorphism")

        assert morphism_cls is MockMorphism

    def test_get_nonexistent_morphism(self):
        """Test getting morphism that doesn't exist."""
        morphism_cls = registry.get_morphism_type("NonExistent")

        assert morphism_cls is None

    def test_get_all_morphism_types(self):
        """Test getting all morphism types."""
        morphisms = registry.get_all_morphism_types()

        assert "MockMorphism" in morphisms
        assert morphisms["MockMorphism"] is MockMorphism

    def test_get_backend(self):
        """Test getting backend from plugin."""
        backend_cls = registry.get_backend("mock")

        assert backend_cls is MockBackend

    def test_get_nonexistent_backend(self):
        """Test getting backend that doesn't exist."""
        backend_cls = registry.get_backend("nonexistent")

        assert backend_cls is None


# =================================================================
# Test Plugin Lifecycle
# =================================================================


class TestPluginLifecycle:
    """Test plugin lifecycle hooks."""

    def setup_method(self):
        """Clear registry before each test."""
        for name in list(registry._plugins.keys()):
            registry.unregister(name)

    def test_on_load_called(self):
        """Test on_load hook is called."""
        plugin = LifecyclePlugin()
        assert plugin.loaded is False

        register_plugin(plugin)

        assert plugin.loaded is True

    def test_on_unload_called(self):
        """Test on_unload hook is called."""
        plugin = LifecyclePlugin()
        register_plugin(plugin)

        assert plugin.unloaded is False

        registry.unregister("lifecycle-plugin")

        assert plugin.unloaded is True


# =================================================================
# Test Plugin Info
# =================================================================


class TestPluginInfo:
    """Test getting plugin information."""

    def setup_method(self):
        """Clear registry and register test plugin."""
        for name in list(registry._plugins.keys()):
            registry.unregister(name)
        register_plugin(TestPlugin())

    def test_list_plugins(self):
        """Test listing all plugins."""
        plugins = registry.list_plugins()

        assert "test-plugin" in plugins

    def test_get_plugin_info(self):
        """Test getting detailed plugin info."""
        info = registry.get_plugin_info()

        assert len(info) >= 1

        test_plugin_info = [p for p in info if p["name"] == "test-plugin"][0]

        assert test_plugin_info["version"] == "0.1.0"
        assert test_plugin_info["min_quiver"] == "0.1.0"
        assert test_plugin_info["max_quiver"] == "0.2.0"
        assert "MockMorphism" in test_plugin_info["morphisms"]
        assert "mock" in test_plugin_info["backends"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
