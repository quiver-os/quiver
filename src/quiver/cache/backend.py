"""Cache backend abstraction for Quiver."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Any, Optional


class CacheBackend(ABC):
    """
    Abstract base class for cache backends.

    Supports different cache implementations (SQLite, Redis, etc.)
    while providing a uniform interface.
    """

    @abstractmethod
    def get(self, key: str) -> Optional[Any]:
        """
        Retrieve value from cache.

        Args:
            key: Cache key

        Returns:
            Cached value if found and not expired, None otherwise
        """
        pass

    @abstractmethod
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Store value in cache.

        Args:
            key: Cache key
            value: Value to cache
            ttl: Time to live in seconds (None = no expiration)
        """
        pass

    @abstractmethod
    def delete(self, key: str) -> None:
        """
        Delete value from cache.

        Args:
            key: Cache key
        """
        pass

    @abstractmethod
    def clear(self) -> None:
        """Clear all cached values."""
        pass

    @abstractmethod
    def exists(self, key: str) -> bool:
        """
        Check if key exists in cache.

        Args:
            key: Cache key

        Returns:
            True if key exists and is not expired
        """
        pass

    def get_stats(self) -> dict:
        """
        Get cache statistics.

        Returns:
            Dictionary with cache stats
        """
        return {"backend": self.__class__.__name__, "stats": "not implemented"}


class NullCache(CacheBackend):
    """
    Null cache implementation - doesn't cache anything.

    Useful for testing or when caching is disabled.
    """

    def get(self, key: str) -> Optional[Any]:
        """Always returns None."""
        return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Does nothing."""
        pass

    def delete(self, key: str) -> None:
        """Does nothing."""
        pass

    def clear(self) -> None:
        """Does nothing."""
        pass

    def exists(self, key: str) -> bool:
        """Always returns False."""
        return False


class InMemoryCache(CacheBackend):
    """
    Simple in-memory cache implementation.

    Useful for testing and single-process applications.
    """

    def __init__(self) -> None:
        self._cache: dict[str, tuple[Any, Optional[datetime]]] = {}
        self._hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[Any]:
        """Retrieve from memory cache."""
        if key not in self._cache:
            self._misses += 1
            return None

        value, expiry = self._cache[key]

        if expiry is not None and datetime.now() > expiry:
            # Expired
            del self._cache[key]
            self._misses += 1
            return None

        self._hits += 1
        return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store in memory cache."""
        expiry = None
        if ttl is not None:
            expiry = datetime.now() + timedelta(seconds=ttl)

        self._cache[key] = (value, expiry)

    def delete(self, key: str) -> None:
        """Delete from memory cache."""
        if key in self._cache:
            del self._cache[key]

    def clear(self) -> None:
        """Clear memory cache."""
        self._cache.clear()
        self._hits = 0
        self._misses = 0

    def exists(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        return self.get(key) is not None

    def get_stats(self) -> dict:
        """Get cache statistics."""
        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0

        return {
            "backend": "InMemoryCache",
            "size": len(self._cache),
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{hit_rate:.2%}",
        }
