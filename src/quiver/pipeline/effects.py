"""Friendly effect name parsing."""

from quiver.effects import Effect

# Mapping from friendly names to Effect enums
EFFECT_MAP = {
    "pure": Effect.PURE,
    "io": Effect.IO,
    "file": Effect.IO,
    "network": Effect.NETWORK,
    "api": Effect.NETWORK | Effect.TIME,
    "database": Effect.DATABASE,
    "db": Effect.DATABASE,
    "random": Effect.RANDOM,
    "llm": Effect.NETWORK | Effect.RANDOM | Effect.TIME,
    "time": Effect.TIME,
}


def parse_effect(effect_str: str | Effect) -> Effect:
    """
    Parse friendly effect string to Effect enum.

    Args:
        effect_str: Comma-separated effect names or Effect enum

    Returns:
        Combined Effect enum

    Examples:
        >>> parse_effect("pure")
        Effect.PURE
        >>> parse_effect("network, time")
        Effect.NETWORK | Effect.TIME
        >>> parse_effect("api")  # Shorthand for network + time
        Effect.NETWORK | Effect.TIME
        >>> parse_effect("llm")  # Shorthand for network + random + time
        Effect.NETWORK | Effect.RANDOM | Effect.TIME
    """
    # If already an Effect, return as-is
    if isinstance(effect_str, Effect):
        return effect_str

    # Split by comma and strip whitespace
    parts = [part.strip().lower() for part in effect_str.split(",")]

    # Combine effects
    combined = Effect.PURE
    for part in parts:
        if part in EFFECT_MAP:
            if combined == Effect.PURE:
                combined = EFFECT_MAP[part]
            else:
                combined = combined | EFFECT_MAP[part]
        else:
            raise ValueError(
                f"Unknown effect: '{part}'\n"
                f"Valid effects: {', '.join(sorted(EFFECT_MAP.keys()))}"
            )

    return combined
