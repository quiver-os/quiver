"""
Sample datasets for demonstrating relational queries.

These datasets are small but realistic, perfect for testing and examples.
"""

from quiver.experimental.relations.datasets.biomedical import (
    create_biomedical_dataset,
    load_biomedical_kg,
)

__all__ = [
    "create_biomedical_dataset",
    "load_biomedical_kg",
]
