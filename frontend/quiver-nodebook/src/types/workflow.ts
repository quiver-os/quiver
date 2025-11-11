// Quiver Nodebook Type Definitions

// Input/Output port definition
export interface Port {
  name: string;
  type: string;
  label?: string;
  tooltip?: string;
  default?: any;
  min?: number | null;
  max?: number | null;
  step?: number | null;
  multiline?: boolean;
  placeholder?: string;
  required?: boolean;
}

// Node definition from the API
export interface NodeDefinition {
  id: string;
  name: string;
  category: string;
  description?: string;
  inputs: Port[];
  outputs: Port[];
  is_pure: boolean;
  color?: string;
}

// Workflow node instance (in the canvas)
export interface WorkflowNode {
  id: string;
  type: string;
  position: { x: number; y: number };
  data: {
    label: string;
    nodeType: string;
    inputs: Port[];
    outputs: Port[];
    is_pure: boolean;
    parameters?: Record<string, unknown>;
  };
}

// Workflow edge (connection between nodes)
export interface WorkflowEdge {
  id: string;
  source: string;
  target: string;
  sourceHandle?: string;
  targetHandle?: string;
}

// Workflow definition for execution
export interface Workflow {
  nodes: WorkflowNode[];
  edges: WorkflowEdge[];
}

// API Response types
export interface NodesResponse {
  nodes: NodeDefinition[];
}

export interface ExecutionRequest {
  workflow: Workflow;
}

export interface ExecutionTraceItem {
  node_id: string;
  class_type: string;
  inputs: Record<string, any>;
  outputs: any;
  status: 'success' | 'error';
  error?: string;
}

export interface ExecutionResponse {
  status: 'success' | 'error';
  result?: unknown;
  error?: string;
  trace?: ExecutionTraceItem[];
  execution_order?: string[];
}
