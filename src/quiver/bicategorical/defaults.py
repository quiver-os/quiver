"""
Default rewrite rules registration.

This module registers the standard optimization rules with the global registry.
Import this module to enable default optimizations.
"""

from quiver.bicategorical.rewrite import register_rewrite
from quiver.bicategorical.rules import (
    FilterFusion,
    TransformFusion,
    IdentityElimination,
    ConstantFolding,
)


def register_default_rules():
    """Register all default optimization rules."""
    # Register rules (will be sorted by priority)
    register_rewrite(FilterFusion())
    register_rewrite(TransformFusion())
    register_rewrite(IdentityElimination())
    register_rewrite(ConstantFolding())


# Auto-register on import
register_default_rules()
