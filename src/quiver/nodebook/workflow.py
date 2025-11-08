"""
Workflow representation for Quiver Nodebook.

Defines:
- WorkflowNode: A node instance in a workflow
- Edge: Connection between nodes
- Workflow: Complete workflow with nodes and edges
"""

from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional
import json


@dataclass
class WorkflowNode:
    """A node instance in a workflow.

    Represents a single node with its configuration and position.
    Inputs can be either literal values or references to other nodes.

    Examples:
        >>> WorkflowNode(
        ...     id="1",
        ...     class_type="AddNumbers",
        ...     inputs={"a": 5, "b": 3}
        ... )
        >>> WorkflowNode(
        ...     id="2",
        ...     class_type="AddNumbers",
        ...     inputs={"a": ["1", 0], "b": 10}  # Reference to node 1, output 0
        ... )
    """

    id: str
    class_type: str
    inputs: Dict[str, Any]
    position: Optional[Dict[str, float]] = None

    def __post_init__(self):
        """Initialize position if not provided."""
        if self.position is None:
            self.position = {"x": 0, "y": 0}


@dataclass
class Edge:
    """Connection between two nodes.

    Represents data flow from one node's output to another node's input.

    Examples:
        >>> Edge(
        ...     source="1",
        ...     source_output=0,
        ...     target="2",
        ...     target_input="a"
        ... )
    """

    source: str  # Source node ID
    source_output: int  # Output index
    target: str  # Target node ID
    target_input: str  # Input parameter name


class Workflow:
    """Workflow representation.

    A workflow is a directed acyclic graph (DAG) of nodes connected by edges.
    Supports serialization to/from JSON and Python files.

    Examples:
        >>> workflow = Workflow("Math Pipeline")
        >>> workflow.add_node(WorkflowNode(
        ...     id="1",
        ...     class_type="AddNumbers",
        ...     inputs={"a": 5, "b": 3}
        ... ))
        >>> workflow.add_node(WorkflowNode(
        ...     id="2",
        ...     class_type="AddNumbers",
        ...     inputs={"a": ["1", 0], "b": 10}
        ... ))
        >>> workflow.add_edge(Edge(
        ...     source="1",
        ...     source_output=0,
        ...     target="2",
        ...     target_input="a"
        ... ))
    """

    def __init__(self, name: str = "Untitled"):
        """Initialize workflow.

        Args:
            name: Workflow name (for display and file naming)
        """
        self.name = name
        self.nodes: Dict[str, WorkflowNode] = {}
        self.edges: List[Edge] = []

    def add_node(self, node: WorkflowNode) -> None:
        """Add a node to the workflow.

        Args:
            node: Node to add

        Raises:
            ValueError: If node ID already exists
        """
        if node.id in self.nodes:
            raise ValueError(f"Node with id '{node.id}' already exists")

        self.nodes[node.id] = node

    def remove_node(self, node_id: str) -> None:
        """Remove a node and all connected edges.

        Args:
            node_id: ID of node to remove
        """
        if node_id in self.nodes:
            del self.nodes[node_id]

        # Remove edges connected to this node
        self.edges = [
            edge for edge in self.edges
            if edge.source != node_id and edge.target != node_id
        ]

    def add_edge(self, edge: Edge) -> None:
        """Add an edge to the workflow.

        Args:
            edge: Edge to add

        Raises:
            ValueError: If source or target node doesn't exist
        """
        if edge.source not in self.nodes:
            raise ValueError(f"Source node '{edge.source}' doesn't exist")

        if edge.target not in self.nodes:
            raise ValueError(f"Target node '{edge.target}' doesn't exist")

        self.edges.append(edge)

    def remove_edge(self, source: str, target: str, target_input: str) -> None:
        """Remove an edge.

        Args:
            source: Source node ID
            target: Target node ID
            target_input: Target input parameter name
        """
        self.edges = [
            edge for edge in self.edges
            if not (edge.source == source and
                    edge.target == target and
                    edge.target_input == target_input)
        ]

    def get_node(self, node_id: str) -> Optional[WorkflowNode]:
        """Get node by ID.

        Args:
            node_id: Node ID

        Returns:
            WorkflowNode or None if not found
        """
        return self.nodes.get(node_id)

    def get_edges_for_node(self, node_id: str) -> List[Edge]:
        """Get all edges connected to a node.

        Args:
            node_id: Node ID

        Returns:
            List of edges where node is source or target
        """
        return [
            edge for edge in self.edges
            if edge.source == node_id or edge.target == node_id
        ]

    def to_json(self) -> dict:
        """Export workflow to JSON format.

        Returns:
            Dictionary that can be serialized to JSON

        Examples:
            >>> workflow.to_json()
            {
                "name": "Math Pipeline",
                "nodes": {
                    "1": {
                        "class_type": "AddNumbers",
                        "inputs": {"a": 5, "b": 3},
                        "position": {"x": 0, "y": 0}
                    }
                },
                "edges": [...]
            }
        """
        return {
            "name": self.name,
            "nodes": {
                node_id: {
                    "class_type": node.class_type,
                    "inputs": node.inputs,
                    "position": node.position
                }
                for node_id, node in self.nodes.items()
            },
            "edges": [
                {
                    "source": edge.source,
                    "source_output": edge.source_output,
                    "target": edge.target,
                    "target_input": edge.target_input
                }
                for edge in self.edges
            ]
        }

    @classmethod
    def from_json(cls, data: dict) -> "Workflow":
        """Import workflow from JSON format.

        Args:
            data: Dictionary from JSON

        Returns:
            Workflow instance

        Examples:
            >>> data = {"name": "Pipeline", "nodes": {...}, "edges": [...]}
            >>> workflow = Workflow.from_json(data)
        """
        workflow = cls(name=data.get("name", "Untitled"))

        # Add nodes
        for node_id, node_data in data.get("nodes", {}).items():
            workflow.add_node(WorkflowNode(
                id=node_id,
                class_type=node_data["class_type"],
                inputs=node_data["inputs"],
                position=node_data.get("position")
            ))

        # Add edges
        for edge_data in data.get("edges", []):
            workflow.add_edge(Edge(
                source=edge_data["source"],
                source_output=edge_data["source_output"],
                target=edge_data["target"],
                target_input=edge_data["target_input"]
            ))

        return workflow

    def to_json_string(self, indent: int = 2) -> str:
        """Export workflow to JSON string.

        Args:
            indent: JSON indentation level

        Returns:
            JSON string
        """
        return json.dumps(self.to_json(), indent=indent)

    @classmethod
    def from_json_string(cls, json_str: str) -> "Workflow":
        """Import workflow from JSON string.

        Args:
            json_str: JSON string

        Returns:
            Workflow instance
        """
        data = json.loads(json_str)
        return cls.from_json(data)

    def __repr__(self) -> str:
        return (
            f"<Workflow '{self.name}': "
            f"{len(self.nodes)} nodes, {len(self.edges)} edges>"
        )
