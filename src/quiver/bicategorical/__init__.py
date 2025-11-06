"""
Layer 6: Bicategorical Structure

This module implements bicategorical structure for Quiver, enabling
automatic query optimization through rewrite rules.

A bicategory has:
- Objects: Types (same as Layer 1)
- 1-morphisms: Morphisms between types (same as Layer 1)
- 2-morphisms: Transformations between morphisms (rewrites)

Key concepts:
- TwoMorphism: A rewrite from one morphism to another (proving equivalence)
- RewriteRule: A pattern-based transformation that preserves semantics
- CostModel: Compares costs of equivalent morphisms
- Optimizer: Finds optimal execution plans by applying rewrite rules

Optimization strategies:
- Fusion: Combine consecutive operations (filter >> filter, transform >> transform)
- Pushdown: Move filters closer to data sources
- Strength reduction: Replace expensive operations with cheaper equivalents
- Dead code elimination: Remove unused computations
- Constant folding: Evaluate constants at compile time

Mathematical foundation:
In a bicategory, we have:
- Horizontal composition: f >> g (composition of 1-morphisms)
- Vertical composition: α • β (composition of 2-morphisms)
- Identity 2-morphism: id_f for each 1-morphism f
- Interchange law: (α • β) ⊗ (γ • δ) = (α ⊗ γ) • (β ⊗ δ)

This enables equational reasoning about program transformations.
"""

from quiver.bicategorical.two_morphism import TwoMorphism, identity_2
from quiver.bicategorical.rewrite import (
    RewriteRule,
    RewriteRuleRegistry,
    register_rewrite,
)
from quiver.bicategorical.rules import (
    FilterFusion,
    TransformFusion,
    IdentityElimination,
    ConstantFolding,
)
from quiver.bicategorical.cost import (
    CostModel,
    DefaultCostModel,
    MonetaryCostModel,
    LatencyCostModel,
    CompositeCostModel,
)
from quiver.bicategorical.optimizer import Optimizer, optimize

# Register default rules
from quiver.bicategorical import defaults  # noqa: F401

__all__ = [
    # 2-morphisms
    "TwoMorphism",
    "identity_2",
    # Rewrite infrastructure
    "RewriteRule",
    "RewriteRuleRegistry",
    "register_rewrite",
    # Concrete rules
    "FilterFusion",
    "TransformFusion",
    "IdentityElimination",
    "ConstantFolding",
    # Cost model
    "CostModel",
    "DefaultCostModel",
    "MonetaryCostModel",
    "LatencyCostModel",
    "CompositeCostModel",
    # Optimizer
    "Optimizer",
    "optimize",
]
