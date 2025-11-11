"""Example nodes for Quiver Nodebook.

This package contains example node implementations across various categories:
- math: Mathematical operations (Add, Multiply, etc.)
- text: Text manipulation (Concatenate, Format, etc.)
- logic: Logic and comparison operations (If-Then-Else, AND, OR, etc.)
- data: Data structures and manipulation (Lists, Dicts, Filter, etc.)
- constants: Constant values and utilities
- agents: LLM agents and conversational AI
- vectordb: Vector database operations for embeddings

All nodes are automatically registered with the global registry when imported.
"""

# Import all node modules to trigger @node decorator registration
from . import math
from . import text
from . import logic
from . import data
from . import constants
from . import agents
from . import vectordb

__all__ = [
    "math",
    "text",
    "logic",
    "data",
    "constants",
    "agents",
    "vectordb",
]
