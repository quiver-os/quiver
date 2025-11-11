"""FastAPI server for Quiver Nodebook."""

from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from quiver.nodebook import Workflow, registry
from quiver.nodebook.executor import SimpleExecutor, ExecutionError, CycleDetectedError, ExecutionResult
from quiver.nodebook.nodes import math, text, logic, data, constants  # Import to register nodes


# API Models
class ExecuteRequest(BaseModel):
    """Request to execute a workflow."""
    workflow: Dict[str, Any]  # JSON workflow
    target_node: str | None = None  # Optional target node for lazy execution


class ExecutionTraceItem(BaseModel):
    """Single node execution trace."""
    node_id: str
    class_type: str
    inputs: Dict[str, Any]
    outputs: Any = None
    status: str
    error: str | None = None


class ExecuteResponse(BaseModel):
    """Response from workflow execution."""
    success: bool
    result: Any = None
    error: str | None = None
    trace: list[ExecutionTraceItem] = []
    execution_order: list[str] = []


class NodesResponse(BaseModel):
    """Response containing all available nodes."""
    nodes: Dict[str, Dict[str, Any]]  # node_id -> schema


# FastAPI app
app = FastAPI(
    title="Quiver Nodebook API",
    description="HTTP API for executing visual workflows",
    version="0.3.0"
)

# CORS middleware for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, configure this properly
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Initialize executor
executor = SimpleExecutor(registry)


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "name": "Quiver Nodebook API",
        "version": "0.3.0",
        "endpoints": {
            "nodes": "/api/nodes",
            "execute": "/api/execute"
        }
    }


@app.get("/api/nodes", response_model=NodesResponse)
async def get_nodes():
    """Get all available nodes with their schemas.

    Returns:
        Dictionary mapping node_id to schema for all registered nodes

    Example:
        GET /api/nodes

        {
            "nodes": {
                "AddNumbers": {
                    "display_name": "Add Numbers",
                    "category": "math",
                    "inputs": [...],
                    "outputs": [...]
                }
            }
        }
    """
    try:
        schemas = registry.get_all_schemas()
        return NodesResponse(nodes=schemas)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve nodes: {str(e)}")


@app.post("/api/execute", response_model=ExecuteResponse)
async def execute_workflow(request: ExecuteRequest):
    """Execute a workflow.

    Args:
        request: ExecuteRequest containing:
            - workflow: JSON workflow definition
            - target_node: Optional node ID to execute up to

    Returns:
        ExecuteResponse with result or error

    Example:
        POST /api/execute
        {
            "workflow": {
                "name": "Math Pipeline",
                "nodes": {
                    "1": {
                        "class_type": "AddNumbers",
                        "inputs": {"a": 5, "b": 3}
                    }
                },
                "edges": []
            }
        }

        Response:
        {
            "success": true,
            "result": [8]
        }
    """
    try:
        # Deserialize workflow from JSON
        print(f"[DEBUG] Received workflow request: {request.workflow}")
        workflow = Workflow.from_json(request.workflow)
        print(f"[DEBUG] Deserialized workflow: {workflow.name} with {len(workflow.nodes)} nodes")

        # Execute workflow with trace
        execution_result = executor.execute(workflow, target_node=request.target_node, return_trace=True)
        print(f"[DEBUG] Execution result: {execution_result.result} (type: {type(execution_result.result)})")

        # Convert trace to response format
        trace_items = [
            ExecutionTraceItem(
                node_id=t.node_id,
                class_type=t.class_type,
                inputs=t.inputs,
                outputs=list(t.outputs) if isinstance(t.outputs, tuple) else t.outputs,
                status=t.status,
                error=t.error
            )
            for t in execution_result.trace
        ]

        # Return success response
        return ExecuteResponse(
            success=True,
            result=list(execution_result.result) if isinstance(execution_result.result, tuple) else execution_result.result,
            trace=trace_items,
            execution_order=execution_result.execution_order
        )

    except CycleDetectedError as e:
        # Workflow contains a cycle
        return ExecuteResponse(
            success=False,
            error=f"Workflow contains a cycle: {str(e)}"
        )

    except ExecutionError as e:
        # Node execution failed
        return ExecuteResponse(
            success=False,
            error=f"Execution failed: {str(e)}"
        )

    except Exception as e:
        # Unexpected error
        return ExecuteResponse(
            success=False,
            error=f"Unexpected error: {str(e)}"
        )


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "nodes_registered": len(registry),
        "version": "0.3.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
