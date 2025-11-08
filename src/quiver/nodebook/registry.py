"""
Node registry for Quiver Nodebook.

Provides:
- NodeRegistry: Global registry of available nodes
- node: Decorator for auto-registration
"""

from typing import Dict, Type
from .node import Node


class NodeRegistry:
    """Global registry of available nodes.

    Maintains a mapping of node IDs to node classes.
    Used by the API server to:
    - List available nodes
    - Get node schemas
    - Instantiate nodes for execution

    Examples:
        >>> registry = NodeRegistry()
        >>> registry.register("AddNumbers", AddNumbers)
        >>> schemas = registry.get_all_schemas()
    """

    def __init__(self):
        """Initialize empty registry."""
        self.nodes: Dict[str, Type[Node]] = {}

    def register(self, node_id: str, node_class: Type[Node]) -> None:
        """Register a node class.

        Args:
            node_id: Unique identifier for this node type
            node_class: Node class to register

        Raises:
            ValueError: If node_id already registered
            TypeError: If node_class is not a Node subclass
        """
        if node_id in self.nodes:
            raise ValueError(f"Node '{node_id}' is already registered")

        if not issubclass(node_class, Node):
            raise TypeError(f"{node_class} must be a subclass of Node")

        self.nodes[node_id] = node_class

    def unregister(self, node_id: str) -> None:
        """Unregister a node.

        Args:
            node_id: Node ID to unregister
        """
        if node_id in self.nodes:
            del self.nodes[node_id]

    def get(self, node_id: str) -> Type[Node]:
        """Get node class by ID.

        Args:
            node_id: Node ID

        Returns:
            Node class

        Raises:
            KeyError: If node_id not found
        """
        if node_id not in self.nodes:
            raise KeyError(f"Node '{node_id}' not found in registry")

        return self.nodes[node_id]

    def get_schema(self, node_id: str) -> dict:
        """Get node schema for API.

        Args:
            node_id: Node ID

        Returns:
            Schema dictionary

        Raises:
            KeyError: If node_id not found
        """
        node_class = self.get(node_id)
        return node_class.schema.to_dict()

    def get_all_schemas(self) -> dict:
        """Get all node schemas.

        Returns:
            Dictionary mapping node_id -> schema
        """
        return {
            node_id: self.get_schema(node_id)
            for node_id in self.nodes
        }

    def list_nodes(self) -> list:
        """List all registered node IDs.

        Returns:
            List of node IDs
        """
        return list(self.nodes.keys())

    def __contains__(self, node_id: str) -> bool:
        """Check if node is registered.

        Args:
            node_id: Node ID to check

        Returns:
            True if registered, False otherwise
        """
        return node_id in self.nodes

    def __len__(self) -> int:
        """Get number of registered nodes.

        Returns:
            Number of nodes
        """
        return len(self.nodes)

    def __repr__(self) -> str:
        return f"<NodeRegistry: {len(self.nodes)} nodes>"


# Global registry instance
registry = NodeRegistry()


def node(node_id: str):
    """Decorator for auto-registering nodes.

    Automatically registers a node class with the global registry.

    Args:
        node_id: Unique identifier for this node type

    Examples:
        >>> @node("AddNumbers")
        ... class AddNumbers(Node):
        ...     schema = Schema(...)
        ...     def execute(self, a, b):
        ...         return (a + b,)
    """
    def decorator(cls: Type[Node]) -> Type[Node]:
        registry.register(node_id, cls)
        return cls

    return decorator
