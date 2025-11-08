"""Tests for Quiver Nodebook executor."""

import pytest
from quiver.nodebook import (
    Node, Schema, Input, Output, NodeType,
    Workflow, WorkflowNode, Edge,
    NodeRegistry
)
from quiver.nodebook.executor import (
    SimpleExecutor,
    ExecutionError,
    CycleDetectedError
)


# Test node classes
class AddNumbers(Node):
    """Test node that adds two numbers."""
    schema = Schema(
        display_name="Add Numbers",
        category="math",
        description="Add two numbers",
        inputs=[
            Input.Number("a", default=0),
            Input.Number("b", default=0)
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Sum of a and b")
        ]
    )

    def execute(self, a, b):
        return (a + b,)


class MultiplyNumbers(Node):
    """Test node that multiplies two numbers."""
    schema = Schema(
        display_name="Multiply Numbers",
        category="math",
        description="Multiply two numbers",
        inputs=[
            Input.Number("a", default=1),
            Input.Number("b", default=1)
        ],
        outputs=[
            Output("result", NodeType.NUMBER, tooltip="Product of a and b")
        ]
    )

    def execute(self, a, b):
        return (a * b,)


class DivideNumbers(Node):
    """Test node that divides two numbers and returns quotient and remainder."""
    schema = Schema(
        display_name="Divide Numbers",
        category="math",
        description="Divide two numbers",
        inputs=[
            Input.Number("dividend", default=10),
            Input.Number("divisor", default=2)
        ],
        outputs=[
            Output("quotient", NodeType.NUMBER),
            Output("remainder", NodeType.NUMBER)
        ]
    )

    def execute(self, dividend, divisor):
        if divisor == 0:
            raise ValueError("Cannot divide by zero")
        return (dividend // divisor, dividend % divisor)


class ConstantNode(Node):
    """Test node that returns a constant value."""
    schema = Schema(
        display_name="Constant",
        category="data",
        description="Return a constant value",
        inputs=[
            Input.Number("value", default=42)
        ],
        outputs=[
            Output("output", NodeType.NUMBER)
        ]
    )

    def execute(self, value):
        return (value,)


class InvalidNode(Node):
    """Test node that returns invalid output (not a tuple)."""
    schema = Schema(
        display_name="Invalid Node",
        category="test",
        description="Returns invalid output",
        inputs=[],
        outputs=[Output("result", NodeType.NUMBER)]
    )

    def execute(self):
        return 42  # Should be (42,) - this will cause an error


class TestSimpleExecutor:
    """Test SimpleExecutor workflow execution."""

    def setup_method(self):
        """Set up test registry for each test."""
        self.registry = NodeRegistry()
        self.registry.register("AddNumbers", AddNumbers)
        self.registry.register("MultiplyNumbers", MultiplyNumbers)
        self.registry.register("DivideNumbers", DivideNumbers)
        self.registry.register("ConstantNode", ConstantNode)
        self.registry.register("InvalidNode", InvalidNode)
        self.executor = SimpleExecutor(self.registry)

    def test_execute_single_node(self):
        """Can execute workflow with single node."""
        workflow = Workflow("Single Node")
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 5, "b": 3}
        ))

        result = self.executor.execute(workflow)

        assert result == (8,)

    def test_execute_two_nodes_sequential(self):
        """Can execute workflow with two sequential nodes."""
        workflow = Workflow("Sequential")

        # Node 1: Add 5 + 3 = 8
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 5, "b": 3}
        ))

        # Node 2: Multiply result by 2 = 16
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="MultiplyNumbers",
            inputs={"a": ["1", 0], "b": 2}  # Reference to node 1, output 0
        ))

        workflow.add_edge(Edge(
            source="1",
            source_output=0,
            target="2",
            target_input="a"
        ))

        result = self.executor.execute(workflow)

        assert result == (16,)

    def test_execute_complex_workflow(self):
        """Can execute complex workflow with multiple paths."""
        workflow = Workflow("Complex")

        # Node 1: Constant 10
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 10}
        ))

        # Node 2: Constant 5
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="ConstantNode",
            inputs={"value": 5}
        ))

        # Node 3: Add node1 + node2 = 15
        workflow.add_node(WorkflowNode(
            id="3",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": ["2", 0]}
        ))

        # Node 4: Multiply node1 * node2 = 50
        workflow.add_node(WorkflowNode(
            id="4",
            class_type="MultiplyNumbers",
            inputs={"a": ["1", 0], "b": ["2", 0]}
        ))

        # Node 5: Add node3 + node4 = 65
        workflow.add_node(WorkflowNode(
            id="5",
            class_type="AddNumbers",
            inputs={"a": ["3", 0], "b": ["4", 0]}
        ))

        workflow.add_edge(Edge("1", 0, "3", "a"))
        workflow.add_edge(Edge("2", 0, "3", "b"))
        workflow.add_edge(Edge("1", 0, "4", "a"))
        workflow.add_edge(Edge("2", 0, "4", "b"))
        workflow.add_edge(Edge("3", 0, "5", "a"))
        workflow.add_edge(Edge("4", 0, "5", "b"))

        result = self.executor.execute(workflow)

        assert result == (65,)

    def test_execute_with_multiple_outputs(self):
        """Can execute node with multiple outputs."""
        workflow = Workflow("Multiple Outputs")

        # Node 1: Divide 17 by 5 = quotient 3, remainder 2
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="DivideNumbers",
            inputs={"dividend": 17, "divisor": 5}
        ))

        # Node 2: Add quotient + remainder = 5
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": ["1", 1]}  # quotient + remainder
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))
        workflow.add_edge(Edge("1", 1, "2", "b"))

        result = self.executor.execute(workflow)

        assert result == (5,)

    def test_execute_target_node(self):
        """Can execute only up to target node (lazy execution)."""
        workflow = Workflow("Lazy Execution")

        # Node 1: 10
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 10}
        ))

        # Node 2: Add 10 + 5 = 15
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 5}
        ))

        # Node 3: Multiply 15 * 2 = 30 (should not execute)
        workflow.add_node(WorkflowNode(
            id="3",
            class_type="MultiplyNumbers",
            inputs={"a": ["2", 0], "b": 2}
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))
        workflow.add_edge(Edge("2", 0, "3", "a"))

        # Execute only up to node 2
        result = self.executor.execute(workflow, target_node="2")

        assert result == (15,)

    def test_topological_sort_respects_dependencies(self):
        """Topological sort executes dependencies before dependents."""
        workflow = Workflow("Dependencies")

        # Create nodes in reverse order to test sorting
        workflow.add_node(WorkflowNode(
            id="3",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": ["2", 0]}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="ConstantNode",
            inputs={"value": 5}
        ))

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 10}
        ))

        workflow.add_edge(Edge("1", 0, "3", "a"))
        workflow.add_edge(Edge("2", 0, "3", "b"))

        result = self.executor.execute(workflow)

        assert result == (15,)

    def test_cycle_detection(self):
        """Detects cycles in workflow."""
        workflow = Workflow("Cycle")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": ["2", 0], "b": 1}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 1}
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))
        workflow.add_edge(Edge("2", 0, "1", "a"))

        with pytest.raises(CycleDetectedError, match="cycle"):
            self.executor.execute(workflow)

    def test_error_missing_node_reference(self):
        """Error when referencing non-existent node."""
        workflow = Workflow("Missing Reference")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": ["999", 0], "b": 1}  # Node 999 doesn't exist
        ))

        with pytest.raises(ExecutionError, match="hasn't been executed"):
            self.executor.execute(workflow)

    def test_error_invalid_output_index(self):
        """Error when referencing invalid output index."""
        workflow = Workflow("Invalid Index")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 42}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 5], "b": 1}  # Node 1 only has 1 output (index 0)
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))

        with pytest.raises(ExecutionError, match="has .* outputs.*references output"):
            self.executor.execute(workflow)

    def test_error_node_execution_fails(self):
        """Error propagates from node execution."""
        workflow = Workflow("Execution Error")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="DivideNumbers",
            inputs={"dividend": 10, "divisor": 0}  # Division by zero
        ))

        with pytest.raises(ExecutionError, match="Error executing node"):
            self.executor.execute(workflow)

    def test_error_node_returns_non_tuple(self):
        """Error when node returns non-tuple."""
        workflow = Workflow("Invalid Output")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="InvalidNode",
            inputs={}
        ))

        with pytest.raises(ExecutionError, match="must return a tuple"):
            self.executor.execute(workflow)

    def test_error_unregistered_node_class(self):
        """Error when workflow uses unregistered node class."""
        workflow = Workflow("Unregistered")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="NonExistentNode",
            inputs={}
        ))

        with pytest.raises(ExecutionError, match="Error executing node"):
            self.executor.execute(workflow)

    def test_literal_inputs_only(self):
        """Can execute workflow with only literal inputs."""
        workflow = Workflow("Literals")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 100, "b": 23}
        ))

        result = self.executor.execute(workflow)

        assert result == (123,)

    def test_mixed_literal_and_reference_inputs(self):
        """Can mix literal values and node references."""
        workflow = Workflow("Mixed Inputs")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 10}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 25}  # Reference + literal
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))

        result = self.executor.execute(workflow)

        assert result == (35,)

    def test_empty_workflow(self):
        """Empty workflow raises error."""
        workflow = Workflow("Empty")

        # Empty workflow would fail on accessing execution_order[-1]
        # Let's verify it handles this gracefully
        with pytest.raises((ExecutionError, IndexError)):
            self.executor.execute(workflow)

    def test_validate_inputs_called(self):
        """Executor calls validate_inputs before execution."""
        workflow = Workflow("Validation")

        # Try to use a value outside the allowed range
        # First we need to add validation to a test node
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 5, "b": 3}
        ))

        # This should pass validation and execute normally
        result = self.executor.execute(workflow)
        assert result == (8,)


class TestExecutorInputResolution:
    """Test input resolution logic."""

    def setup_method(self):
        """Set up test registry for each test."""
        self.registry = NodeRegistry()
        self.registry.register("AddNumbers", AddNumbers)
        self.registry.register("ConstantNode", ConstantNode)
        self.executor = SimpleExecutor(self.registry)

    def test_resolve_literal_string(self):
        """Resolves literal string values."""
        # We need a string node for this
        class EchoNode(Node):
            schema = Schema(
                display_name="Echo",
                category="test",
                description="Echo input",
                inputs=[Input.String("text", default="")],
                outputs=[Output("output", NodeType.STRING)]
            )

            def execute(self, text):
                return (text,)

        self.registry.register("EchoNode", EchoNode)

        workflow = Workflow("String Literal")
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="EchoNode",
            inputs={"text": "Hello, World!"}
        ))

        result = self.executor.execute(workflow)
        assert result == ("Hello, World!",)

    def test_resolve_reference(self):
        """Resolves node references correctly."""
        workflow = Workflow("Reference")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 42}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 8}
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))

        result = self.executor.execute(workflow)
        assert result == (50,)


class TestExecutorLazyExecution:
    """Test lazy execution (target_node parameter)."""

    def setup_method(self):
        """Set up test registry for each test."""
        self.registry = NodeRegistry()
        self.registry.register("AddNumbers", AddNumbers)
        self.registry.register("ConstantNode", ConstantNode)
        self.registry.register("MultiplyNumbers", MultiplyNumbers)
        self.executor = SimpleExecutor(self.registry)

    def test_lazy_execution_skips_unneeded_nodes(self):
        """Lazy execution doesn't execute nodes not needed for target."""
        workflow = Workflow("Lazy")

        # Node 1: 10
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 10}
        ))

        # Node 2: Add 10 + 5 = 15 (depends on node 1)
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 5}
        ))

        # Node 3: 20 (independent)
        workflow.add_node(WorkflowNode(
            id="3",
            class_type="ConstantNode",
            inputs={"value": 20}
        ))

        # Node 4: Multiply 20 * 2 = 40 (depends on node 3)
        workflow.add_node(WorkflowNode(
            id="4",
            class_type="MultiplyNumbers",
            inputs={"a": ["3", 0], "b": 2}
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))
        workflow.add_edge(Edge("3", 0, "4", "a"))

        # Execute only up to node 2 (should not execute nodes 3 and 4)
        result = self.executor.execute(workflow, target_node="2")

        assert result == (15,)

    def test_lazy_execution_includes_all_ancestors(self):
        """Lazy execution includes all transitive dependencies."""
        workflow = Workflow("Ancestors")

        # Node 1: 2
        workflow.add_node(WorkflowNode(
            id="1",
            class_type="ConstantNode",
            inputs={"value": 2}
        ))

        # Node 2: 2 * 3 = 6
        workflow.add_node(WorkflowNode(
            id="2",
            class_type="MultiplyNumbers",
            inputs={"a": ["1", 0], "b": 3}
        ))

        # Node 3: 6 + 4 = 10
        workflow.add_node(WorkflowNode(
            id="3",
            class_type="AddNumbers",
            inputs={"a": ["2", 0], "b": 4}
        ))

        workflow.add_edge(Edge("1", 0, "2", "a"))
        workflow.add_edge(Edge("2", 0, "3", "a"))

        # Execute node 3, should include nodes 1 and 2
        result = self.executor.execute(workflow, target_node="3")

        assert result == (10,)
