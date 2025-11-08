"""
Quiver Nodebook - Visual data pipeline builder.

Combines:
- Marimo's Python file format
- ComfyUI's metadata-driven accessibility
- Claude Code's human-in-the-loop AI assistance
- Quiver's categorical foundations
"""

from .node import Node, Schema, Input, Output, NodeType
from .workflow import Workflow, WorkflowNode, Edge
from .registry import NodeRegistry, registry, node

__all__ = [
    # Node system
    "Node",
    "Schema",
    "Input",
    "Output",
    "NodeType",

    # Workflow
    "Workflow",
    "WorkflowNode",
    "Edge",

    # Registry
    "NodeRegistry",
    "registry",
    "node",
]

__version__ = "0.3.0-dev"
