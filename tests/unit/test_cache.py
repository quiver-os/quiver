"""Tests for cache system."""

import tempfile
from pathlib import Path

import pytest

from quiver.cache import CacheBackend, InMemoryCache, NullCache, SQLiteCache


class TestNullCache:
    """Test NullCache implementation."""

    def test_get_always_returns_none(self):
        """NullCache get always returns None."""
        cache = NullCache()
        assert cache.get("key") is None

    def test_set_does_nothing(self):
        """NullCache set does nothing."""
        cache = NullCache()
        cache.set("key", "value")
        assert cache.get("key") is None

    def test_exists_always_false(self):
        """NullCache exists always returns False."""
        cache = NullCache()
        cache.set("key", "value")
        assert not cache.exists("key")

    def test_delete_does_nothing(self):
        """NullCache delete does nothing."""
        cache = NullCache()
        cache.delete("key")
        # Should not raise

    def test_clear_does_nothing(self):
        """NullCache clear does nothing."""
        cache = NullCache()
        cache.clear()
        # Should not raise


class TestInMemoryCache:
    """Test InMemoryCache implementation."""

    def test_basic_get_set(self):
        """Can store and retrieve values."""
        cache = InMemoryCache()
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"

    def test_get_nonexistent_returns_none(self):
        """Getting nonexistent key returns None."""
        cache = InMemoryCache()
        assert cache.get("nonexistent") is None

    def test_overwrite_value(self):
        """Can overwrite existing value."""
        cache = InMemoryCache()
        cache.set("key", "value1")
        cache.set("key", "value2")
        assert cache.get("key") == "value2"

    def test_delete(self):
        """Can delete values."""
        cache = InMemoryCache()
        cache.set("key", "value")
        cache.delete("key")
        assert cache.get("key") is None

    def test_clear(self):
        """Can clear all values."""
        cache = InMemoryCache()
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.clear()
        assert cache.get("key1") is None
        assert cache.get("key2") is None

    def test_exists(self):
        """Exists returns True for present keys."""
        cache = InMemoryCache()
        cache.set("key", "value")
        assert cache.exists("key")
        assert not cache.exists("nonexistent")

    def test_ttl_expiration(self):
        """Values expire after TTL."""
        import time

        cache = InMemoryCache()
        cache.set("key", "value", ttl=1)  # 1 second TTL

        # Should exist immediately
        assert cache.get("key") == "value"

        # Wait for expiration
        time.sleep(1.1)

        # Should be expired
        assert cache.get("key") is None

    def test_stats(self):
        """Can get cache statistics."""
        cache = InMemoryCache()

        # Miss
        cache.get("nonexistent")

        # Hit
        cache.set("key", "value")
        cache.get("key")

        stats = cache.get_stats()
        assert stats["backend"] == "InMemoryCache"
        assert stats["hits"] == 1
        assert stats["misses"] == 1
        assert stats["size"] == 1

    def test_complex_values(self):
        """Can cache complex Python objects."""
        cache = InMemoryCache()

        # Dict
        cache.set("dict", {"a": 1, "b": 2})
        assert cache.get("dict") == {"a": 1, "b": 2}

        # List
        cache.set("list", [1, 2, 3])
        assert cache.get("list") == [1, 2, 3]

        # Nested
        cache.set("nested", {"data": [1, 2, 3], "meta": {"count": 3}})
        assert cache.get("nested") == {"data": [1, 2, 3], "meta": {"count": 3}}


class TestSQLiteCache:
    """Test SQLiteCache implementation."""

    def test_basic_get_set(self):
        """Can store and retrieve values."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            cache = SQLiteCache(db_path=db_path)

            cache.set("key1", "value1")
            assert cache.get("key1") == "value1"

    def test_persistence(self):
        """Values persist across cache instances."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")

            # Create cache and set value
            cache1 = SQLiteCache(db_path=db_path)
            cache1.set("key", "persistent_value")

            # Create new cache instance pointing to same DB
            cache2 = SQLiteCache(db_path=db_path)
            assert cache2.get("key") == "persistent_value"

    def test_ttl_expiration(self):
        """Values expire after TTL."""
        import time

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            cache = SQLiteCache(db_path=db_path)

            cache.set("key", "value", ttl=1)  # 1 second TTL

            # Should exist immediately
            assert cache.get("key") == "value"

            # Wait for expiration
            time.sleep(1.1)

            # Should be expired
            assert cache.get("key") is None

    def test_cleanup_expired(self):
        """Can cleanup expired entries."""
        import time

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            cache = SQLiteCache(db_path=db_path)

            # Add some entries
            cache.set("expired1", "value1", ttl=1)
            cache.set("expired2", "value2", ttl=1)
            cache.set("permanent", "value3")  # No TTL

            # Wait for expiration
            time.sleep(1.1)

            # Cleanup
            deleted = cache.cleanup_expired()
            assert deleted == 2

            # Permanent entry should still exist
            assert cache.get("permanent") == "value3"

    def test_stats(self):
        """Can get cache statistics."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            cache = SQLiteCache(db_path=db_path)

            # Add some entries
            cache.set("key1", "value1")
            cache.set("key2", "value2", ttl=3600)

            # Access
            cache.get("key1")
            cache.get("nonexistent")

            stats = cache.get_stats()
            assert stats["backend"] == "SQLiteCache"
            assert stats["db_path"] == db_path
            assert stats["total_entries"] == 2
            assert stats["hits"] == 1
            assert stats["misses"] == 1

    def test_complex_values(self):
        """Can cache complex Python objects."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            cache = SQLiteCache(db_path=db_path)

            # Dict
            cache.set("dict", {"a": 1, "b": 2})
            assert cache.get("dict") == {"a": 1, "b": 2}

            # List
            cache.set("list", [1, 2, 3])
            assert cache.get("list") == [1, 2, 3]

            # Nested
            cache.set("nested", {"data": [1, 2, 3], "meta": {"count": 3}})
            assert cache.get("nested") == {"data": [1, 2, 3], "meta": {"count": 3}}

    def test_default_db_location(self):
        """Uses default location if no path specified."""
        cache = SQLiteCache()
        assert "/.quiver/cache.db" in cache.db_path

        # Cleanup
        Path(cache.db_path).unlink(missing_ok=True)
