"""SQLite cache backend implementation."""

import json
import pickle
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from .backend import CacheBackend


class SQLiteCache(CacheBackend):
    """
    SQLite-based cache backend.

    Provides persistent caching with zero configuration.
    Perfect for development and single-user scenarios.
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        """
        Initialize SQLite cache.

        Args:
            db_path: Path to SQLite database file.
                     If None, uses ~/.quiver/cache.db
        """
        if db_path is None:
            cache_dir = Path.home() / ".quiver"
            cache_dir.mkdir(exist_ok=True)
            db_path = str(cache_dir / "cache.db")

        self.db_path = db_path
        self._hits = 0
        self._misses = 0
        self._init_db()

    def _init_db(self) -> None:
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache (
                    key TEXT PRIMARY KEY,
                    value BLOB NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    expires_at TIMESTAMP,
                    access_count INTEGER DEFAULT 0,
                    last_accessed TIMESTAMP
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_expires_at
                ON cache(expires_at)
            """)
            conn.commit()

    def get(self, key: str) -> Optional[Any]:
        """Retrieve value from SQLite cache."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT value, expires_at
                FROM cache
                WHERE key = ?
                """,
                (key,),
            )
            row = cursor.fetchone()

            if row is None:
                self._misses += 1
                return None

            value_blob, expires_at = row

            # Check expiration
            if expires_at is not None:
                expiry = datetime.fromisoformat(expires_at)
                if datetime.now() > expiry:
                    # Expired - delete it
                    self.delete(key)
                    self._misses += 1
                    return None

            # Update access stats
            conn.execute(
                """
                UPDATE cache
                SET access_count = access_count + 1,
                    last_accessed = ?
                WHERE key = ?
                """,
                (datetime.now().isoformat(), key),
            )
            conn.commit()

            self._hits += 1

            # Deserialize
            try:
                return pickle.loads(value_blob)
            except Exception:
                # If pickle fails, try JSON
                try:
                    return json.loads(value_blob.decode("utf-8"))
                except Exception:
                    # If both fail, delete corrupted entry
                    self.delete(key)
                    self._misses += 1
                    return None

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store value in SQLite cache."""
        # Serialize value
        try:
            value_blob = pickle.dumps(value)
        except Exception:
            # Fall back to JSON if pickle fails
            value_blob = json.dumps(value).encode("utf-8")

        # Calculate expiration
        created_at = datetime.now()
        expires_at = None
        if ttl is not None:
            expires_at = created_at + timedelta(seconds=ttl)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO cache
                (key, value, created_at, expires_at, access_count, last_accessed)
                VALUES (?, ?, ?, ?, 0, ?)
                """,
                (
                    key,
                    value_blob,
                    created_at.isoformat(),
                    expires_at.isoformat() if expires_at else None,
                    created_at.isoformat(),
                ),
            )
            conn.commit()

    def delete(self, key: str) -> None:
        """Delete value from SQLite cache."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM cache WHERE key = ?", (key,))
            conn.commit()

    def clear(self) -> None:
        """Clear all cached values."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM cache")
            conn.commit()
        self._hits = 0
        self._misses = 0

    def exists(self, key: str) -> bool:
        """Check if key exists and is not expired."""
        return self.get(key) is not None

    def cleanup_expired(self) -> int:
        """
        Remove expired entries from cache.

        Returns:
            Number of entries deleted
        """
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                DELETE FROM cache
                WHERE expires_at IS NOT NULL
                AND expires_at < ?
                """,
                (datetime.now().isoformat(),),
            )
            conn.commit()
            return cursor.rowcount

    def get_stats(self) -> dict:
        """Get cache statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT
                    COUNT(*) as total_entries,
                    SUM(LENGTH(value)) as total_size_bytes,
                    AVG(access_count) as avg_accesses,
                    COUNT(CASE WHEN expires_at IS NULL THEN 1 END) as permanent_entries,
                    COUNT(CASE WHEN expires_at < ? THEN 1 END) as expired_entries
                FROM cache
                """,
                (datetime.now().isoformat(),),
            )
            row = cursor.fetchone()

        total = self._hits + self._misses
        hit_rate = self._hits / total if total > 0 else 0.0

        return {
            "backend": "SQLiteCache",
            "db_path": self.db_path,
            "total_entries": row[0] or 0,
            "total_size_bytes": row[1] or 0,
            "avg_accesses": f"{row[2]:.2f}" if row[2] else "0.00",
            "permanent_entries": row[3] or 0,
            "expired_entries": row[4] or 0,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{hit_rate:.2%}",
        }
