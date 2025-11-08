"""
Workflow executor for Quiver Nodebook.

Implements:
- SimpleExecutor: Sequential execution with topological sort
- Input resolution (literals vs references)
- Cycle detection
"""

from typing import Dict, List, Any, Optional, Type
from collections import deque

from .workflow import Workflow, WorkflowNode
from .node import Node
from .registry import NodeRegistry


class ExecutionError(Exception):
    """Error during workflow execution."""
    pass


class CycleDetectedError(ExecutionError):
    """Workflow contains a cycle."""
    pass


class SimpleExecutor:
    """Sequential workflow executor.

    Executes workflows by:
    1. Performing topological sort to determine execution order
    2. Resolving inputs (literals or references to other nodes)
    3. Executing nodes in order
    4. Storing outputs for use by dependent nodes

    Examples:
        >>> registry = NodeRegistry()
        >>> registry.register("AddNumbers", AddNumbers)
        >>>
        >>> executor = SimpleExecutor(registry)
        >>> result = executor.execute(workflow)
    """

    def __init__(self, registry: NodeRegistry):
        """Initialize executor with node registry.

        Args:
            registry: Registry containing available node classes
        """
        self.registry = registry

    def execute(
        self,
        workflow: Workflow,
        target_node: Optional[str] = None
    ) -> Any:
        """Execute workflow up to target node.

        Args:
            workflow: Workflow to execute
            target_node: Optional node ID to stop at (if None, executes all)

        Returns:
            Tuple of outputs from target node (or last node)

        Raises:
            CycleDetectedError: If workflow contains cycles
            ExecutionError: If execution fails
        """
        # 1. Determine execution order
        try:
            execution_order = self._topological_sort(workflow)
        except ValueError as e:
            raise CycleDetectedError(str(e)) from e

        # 2. Filter to only nodes needed for target (lazy execution)
        if target_node:
            execution_order = self._get_ancestors(workflow, target_node) + [target_node]
            execution_order = [n for n in self._topological_sort(workflow) if n in execution_order]

        # 3. Execute nodes in order
        outputs: Dict[str, tuple] = {}

        for node_id in execution_order:
            try:
                node_data = workflow.nodes[node_id]

                # Get node class
                node_class = self.registry.get(node_data.class_type)

                # Resolve inputs
                inputs = self._resolve_inputs(node_data, outputs)

                # Instantiate and execute
                node_instance = node_class()
                node_instance.validate_inputs(**inputs)
                result = node_instance.execute(**inputs)

                # Store outputs
                if not isinstance(result, tuple):
                    raise ExecutionError(
                        f"Node {node_id} ({node_data.class_type}) must return a tuple, "
                        f"got {type(result)}"
                    )

                outputs[node_id] = result

            except Exception as e:
                raise ExecutionError(
                    f"Error executing node {node_id} ({node_data.class_type}): {e}"
                ) from e

        # Return output from target or last node
        final_node = target_node or execution_order[-1]
        return outputs[final_node]

    def _resolve_inputs(
        self,
        node_data: WorkflowNode,
        outputs: Dict[str, tuple]
    ) -> Dict[str, Any]:
        """Resolve input values from literals or node references.

        Args:
            node_data: Node to resolve inputs for
            outputs: Outputs from previously executed nodes

        Returns:
            Dictionary of resolved input values

        Examples:
            >>> # Literal value
            >>> inputs = {"a": 5}
            >>> resolved = self._resolve_inputs(node, outputs)
            >>> # resolved["a"] == 5
            >>>
            >>> # Reference to node "1", output index 0
            >>> inputs = {"a": ["1", 0]}
            >>> outputs = {"1": (42,)}
            >>> resolved = self._resolve_inputs(node, outputs)
            >>> # resolved["a"] == 42
        """
        resolved = {}

        for param_name, value in node_data.inputs.items():
            if isinstance(value, list) and len(value) == 2:
                # Reference: [node_id, output_index]
                node_id, output_index = value

                if node_id not in outputs:
                    raise ExecutionError(
                        f"Node {node_data.id} references {node_id} which hasn't been executed"
                    )

                node_outputs = outputs[node_id]

                if output_index >= len(node_outputs):
                    raise ExecutionError(
                        f"Node {node_id} has {len(node_outputs)} outputs, "
                        f"but node {node_data.id} references output {output_index}"
                    )

                resolved[param_name] = node_outputs[output_index]
            else:
                # Literal value
                resolved[param_name] = value

        return resolved

    def _topological_sort(self, workflow: Workflow) -> List[str]:
        """Perform topological sort on workflow using Kahn's algorithm.

        Args:
            workflow: Workflow to sort

        Returns:
            List of node IDs in execution order

        Raises:
            ValueError: If workflow contains cycles
        """
        # Build adjacency lists from edges
        in_degree: Dict[str, int] = {node_id: 0 for node_id in workflow.nodes}
        children: Dict[str, List[str]] = {node_id: [] for node_id in workflow.nodes}

        for edge in workflow.edges:
            children[edge.source].append(edge.target)
            in_degree[edge.target] += 1

        # Start with nodes that have no dependencies
        queue = deque([node_id for node_id, degree in in_degree.items() if degree == 0])
        sorted_nodes = []

        while queue:
            node_id = queue.popleft()
            sorted_nodes.append(node_id)

            # Decrease in-degree of children
            for child in children[node_id]:
                in_degree[child] -= 1
                if in_degree[child] == 0:
                    queue.append(child)

        # Check for cycles
        if len(sorted_nodes) != len(workflow.nodes):
            # Find nodes still with dependencies (part of cycle)
            cycle_nodes = [
                node_id for node_id, degree in in_degree.items() if degree > 0
            ]
            raise ValueError(
                f"Workflow contains cycle involving nodes: {cycle_nodes}"
            )

        return sorted_nodes

    def _get_ancestors(self, workflow: Workflow, target_node: str) -> List[str]:
        """Get all ancestor nodes needed to execute target node.

        Uses BFS to find all nodes that target depends on (transitively).

        Args:
            workflow: Workflow containing nodes
            target_node: Node ID to find ancestors for

        Returns:
            List of ancestor node IDs
        """
        # Build reverse adjacency list (parent -> children becomes child -> parents)
        parents: Dict[str, List[str]] = {node_id: [] for node_id in workflow.nodes}

        for edge in workflow.edges:
            parents[edge.target].append(edge.source)

        # BFS to find all ancestors
        visited = set()
        queue = deque([target_node])
        ancestors = []

        while queue:
            node_id = queue.popleft()

            if node_id in visited:
                continue

            visited.add(node_id)

            for parent in parents[node_id]:
                if parent not in visited:
                    queue.append(parent)
                    ancestors.append(parent)

        return ancestors
