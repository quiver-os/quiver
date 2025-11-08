"""Tests for Quiver Nodebook FastAPI server."""

import pytest
from fastapi.testclient import TestClient

from quiver.nodebook.server.api import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestRootEndpoints:
    """Test root and health endpoints."""

    def test_root_endpoint(self, client):
        """Root endpoint returns API info."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
        assert "endpoints" in data

    def test_health_endpoint(self, client):
        """Health endpoint returns status."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "nodes_registered" in data
        assert data["nodes_registered"] > 0  # We have example nodes registered


class TestNodesEndpoint:
    """Test /api/nodes endpoint."""

    def test_get_nodes(self, client):
        """GET /api/nodes returns all registered nodes."""
        response = client.get("/api/nodes")
        assert response.status_code == 200

        data = response.json()
        assert "nodes" in data
        nodes = data["nodes"]

        # Should have our example nodes
        assert "AddNumbers" in nodes
        assert "MultiplyNumbers" in nodes
        assert "ConcatenateText" in nodes
        assert "IfThenElse" in nodes

    def test_node_schemas_have_required_fields(self, client):
        """Each node schema has required fields."""
        response = client.get("/api/nodes")
        data = response.json()
        nodes = data["nodes"]

        for node_id, schema in nodes.items():
            assert "display_name" in schema
            assert "category" in schema
            assert "description" in schema
            assert "inputs" in schema
            assert "outputs" in schema
            assert isinstance(schema["inputs"], list)
            assert isinstance(schema["outputs"], list)


class TestExecuteEndpoint:
    """Test /api/execute endpoint."""

    def test_execute_simple_workflow(self, client):
        """Can execute a simple workflow."""
        workflow_json = {
            "name": "Simple Add",
            "nodes": {
                "1": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": 5, "b": 3},
                    "position": {"x": 0, "y": 0}
                }
            },
            "edges": []
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["result"] == [8]
        assert data["error"] is None

    def test_execute_multi_node_workflow(self, client):
        """Can execute workflow with multiple nodes."""
        workflow_json = {
            "name": "Math Pipeline",
            "nodes": {
                "1": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": 5, "b": 3}
                },
                "2": {
                    "class_type": "MultiplyNumbers",
                    "inputs": {"a": ["1", 0], "b": 2}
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

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["result"] == [16]  # (5 + 3) * 2 = 16

    def test_execute_with_target_node(self, client):
        """Can execute workflow up to target node."""
        workflow_json = {
            "name": "Lazy Execution",
            "nodes": {
                "1": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": 10, "b": 5}
                },
                "2": {
                    "class_type": "MultiplyNumbers",
                    "inputs": {"a": ["1", 0], "b": 2}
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

        # Execute only up to node 1
        response = client.post(
            "/api/execute",
            json={"workflow": workflow_json, "target_node": "1"}
        )
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["result"] == [15]  # Only node 1 executed: 10 + 5

    def test_execute_with_cycle_error(self, client):
        """Execution fails gracefully on cycle."""
        workflow_json = {
            "name": "Cycle",
            "nodes": {
                "1": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": ["2", 0], "b": 1}
                },
                "2": {
                    "class_type": "AddNumbers",
                    "inputs": {"a": ["1", 0], "b": 1}
                }
            },
            "edges": [
                {"source": "1", "source_output": 0, "target": "2", "target_input": "a"},
                {"source": "2", "source_output": 0, "target": "1", "target_input": "a"}
            ]
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is False
        assert "cycle" in data["error"].lower()

    def test_execute_with_missing_node_error(self, client):
        """Execution fails gracefully on missing node class."""
        workflow_json = {
            "name": "Missing Node",
            "nodes": {
                "1": {
                    "class_type": "NonExistentNode",
                    "inputs": {}
                }
            },
            "edges": []
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is False
        assert data["error"] is not None

    def test_execute_with_invalid_workflow_json(self, client):
        """Execution fails gracefully on invalid JSON."""
        workflow_json = {
            "name": "Invalid",
            # Missing required fields
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is False

    def test_execute_text_workflow(self, client):
        """Can execute text manipulation workflow."""
        workflow_json = {
            "name": "Text Processing",
            "nodes": {
                "1": {
                    "class_type": "TextConstant",
                    "inputs": {"value": "hello"}
                },
                "2": {
                    "class_type": "UpperCase",
                    "inputs": {"text": ["1", 0]}
                }
            },
            "edges": [
                {"source": "1", "source_output": 0, "target": "2", "target_input": "text"}
            ]
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["result"] == ["HELLO"]

    def test_execute_logic_workflow(self, client):
        """Can execute logic workflow."""
        workflow_json = {
            "name": "Logic Test",
            "nodes": {
                "1": {
                    "class_type": "CompareNumbers",
                    "inputs": {"a": 5, "b": 10}
                },
                "2": {
                    "class_type": "IfThenElse",
                    "inputs": {
                        "condition": ["1", 1],  # less_than = True
                        "then_value": "Less",
                        "else_value": "Greater"
                    }
                }
            },
            "edges": [
                {"source": "1", "source_output": 1, "target": "2", "target_input": "condition"}
            ]
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        assert data["result"] == ["Less"]

    def test_execute_data_workflow(self, client):
        """Can execute data manipulation workflow."""
        workflow_json = {
            "name": "Data Processing",
            "nodes": {
                "1": {
                    "class_type": "CreateList",
                    "inputs": {"item1": 1, "item2": 5, "item3": 10, "item4": 15, "item5": 20}
                },
                "2": {
                    "class_type": "FilterByThreshold",
                    "inputs": {"numbers": ["1", 0], "threshold": 10}
                }
            },
            "edges": [
                {"source": "1", "source_output": 0, "target": "2", "target_input": "numbers"}
            ]
        }

        response = client.post("/api/execute", json={"workflow": workflow_json})
        assert response.status_code == 200

        data = response.json()
        assert data["success"] is True
        # Result should be ([10, 15, 20], 3)
        assert data["result"][0] == [10, 15, 20]
        assert data["result"][1] == 3
