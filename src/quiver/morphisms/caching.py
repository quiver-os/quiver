"""
Caching wrapper for morphisms.

Provides a CachedMorphism wrapper that adds caching to any morphism,
with automatic safety checks for determinism.

IMPORTANT: Only deterministic morphisms can be safely cached.
Non-deterministic morphisms (like LLM calls with sampling) will raise
an error if you attempt to cache them.

Examples:
    >>> from quiver import Transform, DataType
    >>> from quiver.cache import InMemoryCache
    >>> from quiver.morphisms.caching import CachedMorphism
    >>>
    >>> # Create a deterministic morphism
    >>> double = Transform("double", IntType, IntType)
    >>> cache = InMemoryCache()
    >>>
    >>> # Wrap with caching (safe - deterministic)
    >>> cached_double = CachedMorphism(double, cache)
    >>> result = cached_double.execute(5)  # Executes and caches
    >>> result2 = cached_double.execute(5)  # Returns cached value
    >>>
    >>> # Attempting to cache non-deterministic morphism raises error
    >>> llm = OpenAIChat(...)  # temperature=0.7 (non-deterministic)
    >>> cached_llm = CachedMorphism(llm, cache)  # Raises ValueError!
"""

from typing import Any, Generic, Optional, TypeVar

from ..cache.backend import CacheBackend
from ..core.morphism import Morphism
from ..effects import IO

S = TypeVar("S")  # Source type
T = TypeVar("T")  # Target type


class CachedMorphism(Morphism[S, T], Generic[S, T]):
    """
    Wrapper that adds caching to a morphism.

    Checks is_deterministic before allowing caching. Non-deterministic
    morphisms cannot be cached as they may return different results
    for the same input.

    Attributes:
        inner: The wrapped morphism
        cache: Cache backend to use
        ttl: Time-to-live for cache entries (None = no expiration)

    Examples:
        >>> # Cache a pure transformation
        >>> transform = Transform("parse", RawText, ParsedText)
        >>> cached = CachedMorphism(transform, InMemoryCache(), ttl=3600)
        >>>
        >>> # Cache an API call (deterministic)
        >>> api = APICall("fetch", URL, Data)  # No RANDOM effect
        >>> cached_api = CachedMorphism(api, SQLiteCache("cache.db"))
        >>>
        >>> # LLM with temperature=0 (deterministic) can be cached
        >>> llm = OpenAIChat(..., temperature=0.0)
        >>> cached_llm = CachedMorphism(llm, cache)  # OK!
        >>>
        >>> # LLM with temperature>0 (non-deterministic) cannot
        >>> llm_random = OpenAIChat(..., temperature=0.7)
        >>> cached_random = CachedMorphism(llm_random, cache)  # ValueError!
    """

    def __init__(
        self,
        inner: Morphism[S, T],
        cache: CacheBackend,
        ttl: Optional[int] = None,
    ):
        """
        Create a cached morphism.

        Args:
            inner: Morphism to wrap with caching
            cache: Cache backend to use
            ttl: Time-to-live in seconds (None = no expiration)

        Raises:
            ValueError: If inner morphism is not deterministic
        """
        # Safety check: only deterministic morphisms can be cached
        if not inner.is_deterministic:
            raise ValueError(
                f"Cannot cache non-deterministic morphism '{inner.name}'\n\n"
                f"The morphism has Effect.RANDOM, which means it may return\n"
                f"different results for the same input. Caching would suppress\n"
                f"this non-determinism and produce incorrect results.\n\n"
                f"Solutions:\n"
                f"  1. If this is an LLM, set temperature=0 for deterministic output\n"
                f"  2. Remove caching for this morphism\n"
                f"  3. If the morphism is actually deterministic, override is_deterministic\n\n"
                f"Morphism effects: {inner.effects}\n"
                f"Deterministic: {inner.is_deterministic}"
            )

        # Initialize base morphism
        super().__init__(
            name=f"cached_{inner.name}",
            dom=inner.dom,
            cod=inner.cod,
            cost=inner.cost,
            latency=inner.latency,
        )

        self.inner = inner
        self.cache = cache
        self.ttl = ttl

        # Inherit effects from inner morphism
        self.effects = inner.effects

        # Stats
        self._cache_hits = 0
        self._cache_misses = 0

    @property
    def is_deterministic(self) -> bool:
        """Inherit determinism from inner morphism."""
        return self.inner.is_deterministic

    def execute_impl(self, data: S) -> T:
        """
        Execute with caching.

        Checks cache first. If miss, executes inner morphism and caches result.

        Args:
            data: Input data

        Returns:
            Result (from cache or fresh execution)
        """
        # Generate cache key
        key = self.inner.cache_key(data)

        # Check cache
        cached_value = self.cache.get(key)
        if cached_value is not None:
            self._cache_hits += 1
            return cached_value

        # Cache miss - execute inner morphism
        self._cache_misses += 1
        result = self.inner.execute(data)

        # Store in cache
        self.cache.set(key, result, self.ttl)

        return result

    def execute_io(self, data: S) -> IO[T]:
        """
        Return IO action with caching.

        Note: Cache check happens at execution time, not at IO construction time.
        This preserves referential transparency.

        Args:
            data: Input data

        Returns:
            IO action that will check cache when run
        """
        return IO(lambda: self.execute_impl(data))

    def invalidate(self, data: S) -> None:
        """
        Invalidate cache entry for specific input.

        Args:
            data: Input data whose cache entry should be deleted
        """
        key = self.inner.cache_key(data)
        self.cache.delete(key)

    def clear_cache(self) -> None:
        """Clear all cache entries."""
        self.cache.clear()

    def cache_stats(self) -> dict:
        """
        Get caching statistics.

        Returns:
            Dictionary with cache stats
        """
        total = self._cache_hits + self._cache_misses
        hit_rate = self._cache_hits / total if total > 0 else 0.0

        return {
            "name": self.name,
            "inner": self.inner.name,
            "cache_hits": self._cache_hits,
            "cache_misses": self._cache_misses,
            "total_requests": total,
            "hit_rate": f"{hit_rate:.2%}",
            "cache_backend": self.cache.get_stats(),
        }

    def __repr__(self) -> str:
        """Readable representation."""
        return f"Cached({self.inner.name}): {self.dom} → {self.cod}"


def with_cache(
    morphism: Morphism[S, T],
    cache: CacheBackend,
    ttl: Optional[int] = None,
) -> CachedMorphism[S, T]:
    """
    Convenience function to wrap a morphism with caching.

    Args:
        morphism: Morphism to cache
        cache: Cache backend
        ttl: Time-to-live in seconds

    Returns:
        Cached morphism

    Raises:
        ValueError: If morphism is not deterministic

    Examples:
        >>> from quiver.cache import InMemoryCache
        >>> cache = InMemoryCache()
        >>>
        >>> # Wrap morphism with caching
        >>> cached_transform = with_cache(transform, cache)
        >>>
        >>> # Compose cached morphisms
        >>> pipeline = fetch >> with_cache(parse, cache) >> with_cache(analyze, cache)
    """
    return CachedMorphism(morphism, cache, ttl)
