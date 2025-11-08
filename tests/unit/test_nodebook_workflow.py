"""Tests for Quiver Nodebook workflow system."""

import pytest
import json
from quiver.nodebook import Workflow, WorkflowNode, Edge


class TestWorkflowNode:
    """Test WorkflowNode creation and behavior."""

    def test_create_node(self):
        """Can create a workflow node."""
        node = WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 5, "b": 3}
        )

        assert node.id == "1"
        assert node.class_type == "AddNumbers"
        assert node.inputs == {"a": 5, "b": 3}

    def test_node_with_position(self):
        """Can create node with position."""
        node = WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={},
            position={"x": 100, "y": 200}
        )

        assert node.position == {"x": 100, "y": 200}

    def test_node_default_position(self):
        """Node has default position if not provided."""
        node = WorkflowNode(id="1", class_type="Test", inputs={})

        assert node.position == {"x": 0, "y": 0}

    def test_node_with_reference_inputs(self):
        """Node can have reference inputs."""
        node = WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={
                "a": ["1", 0],  # Reference to node 1, output 0
                "b": 10         # Literal value
            }
        )

        assert node.inputs["a"] == ["1", 0]
        assert node.inputs["b"] == 10


class TestEdge:
    """Test Edge creation."""

    def test_create_edge(self):
        """Can create an edge."""
        edge = Edge(
            source="1",
            source_output=0,
            target="2",
            target_input="a"
        )

        assert edge.source == "1"
        assert edge.source_output == 0
        assert edge.target == "2"
        assert edge.target_input == "a"


class TestWorkflow:
    """Test Workflow creation and manipulation."""

    def test_create_workflow(self):
        """Can create a workflow."""
        workflow = Workflow("Test Pipeline")

        assert workflow.name == "Test Pipeline"
        assert len(workflow.nodes) == 0
        assert len(workflow.edges) == 0

    def test_add_node(self):
        """Can add nodes to workflow."""
        workflow = Workflow()
        node = WorkflowNode(id="1", class_type="Test", inputs={})

        workflow.add_node(node)

        assert "1" in workflow.nodes
        assert workflow.nodes["1"] == node

    def test_add_duplicate_node_raises(self):
        """Adding duplicate node ID raises error."""
        workflow = Workflow()
        node1 = WorkflowNode(id="1", class_type="Test", inputs={})
        node2 = WorkflowNode(id="1", class_type="Test2", inputs={})

        workflow.add_node(node1)

        with pytest.raises(ValueError, match="already exists"):
            workflow.add_node(node2)

    def test_remove_node(self):
        """Can remove nodes from workflow."""
        workflow = Workflow()
        node = WorkflowNode(id="1", class_type="Test", inputs={})

        workflow.add_node(node)
        workflow.remove_node("1")

        assert "1" not in workflow.nodes

    def test_remove_node_removes_edges(self):
        """Removing node also removes connected edges."""
        workflow = Workflow()

        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))
        workflow.add_edge(Edge(source="1", source_output=0, target="2", target_input="a"))

        workflow.remove_node("1")

        assert len(workflow.edges) == 0

    def test_add_edge(self):
        """Can add edges to workflow."""
        workflow = Workflow()

        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))

        edge = Edge(source="1", source_output=0, target="2", target_input="a")
        workflow.add_edge(edge)

        assert len(workflow.edges) == 1
        assert workflow.edges[0] == edge

    def test_add_edge_invalid_source_raises(self):
        """Adding edge with invalid source raises error."""
        workflow = Workflow()
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))

        edge = Edge(source="1", source_output=0, target="2", target_input="a")

        with pytest.raises(ValueError, match="Source node .* doesn't exist"):
            workflow.add_edge(edge)

    def test_add_edge_invalid_target_raises(self):
        """Adding edge with invalid target raises error."""
        workflow = Workflow()
        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))

        edge = Edge(source="1", source_output=0, target="2", target_input="a")

        with pytest.raises(ValueError, match="Target node .* doesn't exist"):
            workflow.add_edge(edge)

    def test_remove_edge(self):
        """Can remove edges from workflow."""
        workflow = Workflow()

        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))
        workflow.add_edge(Edge(source="1", source_output=0, target="2", target_input="a"))

        workflow.remove_edge(source="1", target="2", target_input="a")

        assert len(workflow.edges) == 0

    def test_get_node(self):
        """Can get node by ID."""
        workflow = Workflow()
        node = WorkflowNode(id="1", class_type="Test", inputs={})

        workflow.add_node(node)

        retrieved = workflow.get_node("1")
        assert retrieved == node

    def test_get_node_not_found(self):
        """Getting non-existent node returns None."""
        workflow = Workflow()

        result = workflow.get_node("999")
        assert result is None

    def test_get_edges_for_node(self):
        """Can get all edges for a node."""
        workflow = Workflow()

        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="3", class_type="Test", inputs={}))

        workflow.add_edge(Edge(source="1", source_output=0, target="2", target_input="a"))
        workflow.add_edge(Edge(source="2", source_output=0, target="3", target_input="b"))

        edges = workflow.get_edges_for_node("2")

        assert len(edges) == 2
        assert any(e.source == "1" and e.target == "2" for e in edges)
        assert any(e.source == "2" and e.target == "3" for e in edges)


class TestWorkflowSerialization:
    """Test workflow serialization to/from JSON."""

    def test_to_json(self):
        """Can serialize workflow to JSON."""
        workflow = Workflow("Math Pipeline")

        workflow.add_node(WorkflowNode(
            id="1",
            class_type="AddNumbers",
            inputs={"a": 5, "b": 3},
            position={"x": 0, "y": 0}
        ))

        workflow.add_node(WorkflowNode(
            id="2",
            class_type="AddNumbers",
            inputs={"a": ["1", 0], "b": 10},
            position={"x": 200, "y": 0}
        ))

        workflow.add_edge(Edge(
            source="1",
            source_output=0,
            target="2",
            target_input="a"
        ))

        data = workflow.to_json()

        assert data["name"] == "Math Pipeline"
        assert "1" in data["nodes"]
        assert "2" in data["nodes"]
        assert data["nodes"]["1"]["class_type"] == "AddNumbers"
        assert data["nodes"]["1"]["inputs"] == {"a": 5, "b": 3}
        assert len(data["edges"]) == 1

    def test_from_json(self):
        """Can deserialize workflow from JSON."""
        data = {
            "name": "Test Pipeline",
            "nodes": {
                "1": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": 5, "b": 3},
                    "position": {"x": 0, "y": 0}
                },
                "2": {
                    "class_type": "MultiplyNumbers",
                    "inputs": {"a": ["1", 0], "b": 2},
                    "position": {"x": 200, "y": 0}
                }
            },
            "edges": [
                {
                    "source": "1",
                    "source_output": 0,
                    "target": "2",
                    "target_input": "a"
                }
            ]
        }

        workflow = Workflow.from_json(data)

        assert workflow.name == "Test Pipeline"
        assert len(workflow.nodes) == 2
        assert "1" in workflow.nodes
        assert workflow.nodes["1"].class_type == "AddNumbers"
        assert len(workflow.edges) == 1

    def test_round_trip_json(self):
        """Workflow survives JSON round trip."""
        workflow1 = Workflow("Test")

        workflow1.add_node(WorkflowNode(id="1", class_type="Test", inputs={"x": 5}))
        workflow1.add_node(WorkflowNode(id="2", class_type="Test2", inputs={"y": 10}))
        workflow1.add_edge(Edge(source="1", source_output=0, target="2", target_input="y"))

        data = workflow1.to_json()
        workflow2 = Workflow.from_json(data)

        assert workflow2.name == workflow1.name
        assert len(workflow2.nodes) == len(workflow1.nodes)
        assert len(workflow2.edges) == len(workflow1.edges)

    def test_to_json_string(self):
        """Can serialize to JSON string."""
        workflow = Workflow("Test")
        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))

        json_str = workflow.to_json_string()

        assert isinstance(json_str, str)
        assert "Test" in json_str
        assert "1" in json_str

        # Verify it's valid JSON
        json.loads(json_str)

    def test_from_json_string(self):
        """Can deserialize from JSON string."""
        json_str = '''
        {
            "name": "Test",
            "nodes": {
                "1": {
                    "class_type": "TestNode",
                    "inputs": {}
                }
            },
            "edges": []
        }
        '''

        workflow = Workflow.from_json_string(json_str)

        assert workflow.name == "Test"
        assert "1" in workflow.nodes

    def test_workflow_repr(self):
        """Workflow has readable repr."""
        workflow = Workflow("Test Pipeline")
        workflow.add_node(WorkflowNode(id="1", class_type="Test", inputs={}))
        workflow.add_node(WorkflowNode(id="2", class_type="Test", inputs={}))
        workflow.add_edge(Edge(source="1", source_output=0, target="2", target_input="a"))

        repr_str = repr(workflow)

        assert "Test Pipeline" in repr_str
        assert "2 nodes" in repr_str
        assert "1 edges" in repr_str
