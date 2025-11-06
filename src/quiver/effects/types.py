"""
Effect types for tracking computational effects in Quiver.

This module defines the Effect enum which classifies the side effects
that morphisms may have. This enables:
- Type-safe effect tracking
- Fine-grained control over caching, mocking, and parallelization
- Explicit effect boundaries (pure core, effectful shell)

Based on standard effect systems from functional programming (Haskell's IO,
Scala's ZIO, Koka's effect types).
"""

from enum import Flag, auto


class Effect(Flag):
    """
    Classification of computational effects.

    Effects are combined using bitwise OR (|) to represent morphisms
    with multiple effects.

    Examples:
        >>> Effect.PURE  # No effects
        >>> Effect.DATABASE  # Database read/write
        >>> Effect.NETWORK | Effect.RANDOM  # Network call to non-deterministic API
        >>> Effect.IO | Effect.TIME  # File I/O with timestamps

    Category Theory Note:
    Effects form a join-semilattice under (|), with PURE as bottom (identity).
    This ensures effect composition is well-defined and associative.
    """

    PURE = 0
    """
    No side effects - referentially transparent.

    Pure morphisms:
    - Always return the same output for the same input
    - Have no observable side effects
    - Can be safely cached, memoized, parallelized
    - Compose without restriction

    Examples: mathematical functions, data transformations, parsing
    """

    IO = auto()
    """
    File I/O operations.

    Effects: reading/writing files, filesystem access

    Examples: loading datasets, parsing PDFs, writing logs
    Note: Reading immutable data (e.g., fixed config files) could be
    considered PURE in practice, but we conservatively mark as IO.
    """

    NETWORK = auto()
    """
    Network operations.

    Effects: HTTP requests, API calls, websockets

    Examples: REST APIs, GraphQL queries, downloading data
    Implications:
    - May fail due to network issues
    - Subject to rate limits
    - Latency-sensitive
    - Should be cached when possible
    """

    DATABASE = auto()
    """
    Database operations.

    Effects: SQL queries, graph queries, key-value store access

    Examples: PostgreSQL, Neo4j, Redis
    Implications:
    - Reads may be cacheable
    - Writes are not idempotent
    - Transaction semantics matter
    - Connection pooling needed
    """

    RANDOM = auto()
    """
    Non-deterministic computation.

    Effects: randomness, LLM calls, concurrent races

    Examples:
    - random.random()
    - LLM inference (GPT-4, Claude) - same prompt → different outputs
    - Race conditions in concurrent code

    Implications:
    - Cannot be cached (outputs change per call)
    - Not referentially transparent
    - Testing requires mocking/seeding

    Note: This violates pure functional semantics, but we track it
    explicitly rather than pretending it's pure.
    """

    TIME = auto()
    """
    Time-dependent computation.

    Effects: timestamps, delays, scheduling

    Examples:
    - datetime.now()
    - time.sleep()
    - Rate limiting delays
    - Cron-like scheduling

    Implications:
    - Output depends on when it's called
    - May not be cacheable (depends on TTL)
    - Testing requires time mocking
    """

    @property
    def is_pure(self) -> bool:
        """Check if this effect is pure (no side effects)."""
        return self == Effect.PURE

    @property
    def is_effectful(self) -> bool:
        """Check if this effect has any side effects."""
        return self != Effect.PURE

    def __repr__(self) -> str:
        """Human-readable effect description."""
        if self == Effect.PURE:
            return "Effect.PURE"

        # Handle combined effects
        effects = []
        if Effect.IO in self:
            effects.append("IO")
        if Effect.NETWORK in self:
            effects.append("NETWORK")
        if Effect.DATABASE in self:
            effects.append("DATABASE")
        if Effect.RANDOM in self:
            effects.append("RANDOM")
        if Effect.TIME in self:
            effects.append("TIME")

        if len(effects) == 1:
            return f"Effect.{effects[0]}"
        else:
            return "Effect(" + " | ".join(effects) + ")"


# Commonly used effect combinations
PURE = Effect.PURE
"""Pure computation (no effects)."""

DETERMINISTIC_IO = Effect.IO | Effect.DATABASE
"""I/O that is deterministic (same input → same output)."""

API_CALL = Effect.NETWORK | Effect.TIME
"""Typical API call with network and potential delays."""

LLM_CALL = Effect.NETWORK | Effect.RANDOM | Effect.TIME
"""LLM inference: network call, non-deterministic, with latency."""

FILE_READ = Effect.IO
"""Reading from filesystem."""

FILE_WRITE = Effect.IO | Effect.TIME
"""Writing to filesystem (with timestamp)."""

DB_READ = Effect.DATABASE
"""Database query (read-only)."""

DB_WRITE = Effect.DATABASE | Effect.TIME
"""Database write (with timestamp)."""
