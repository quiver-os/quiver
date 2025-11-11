import { useMemo } from 'react';
import type { Node, Edge } from 'reactflow';

export interface ValidationIssue {
  nodeId: string;
  severity: 'error' | 'warning';
  message: string;
  type: 'missing_input' | 'disconnected' | 'no_outputs';
}

export interface ValidationResult {
  isValid: boolean;
  issues: ValidationIssue[];
  issuesByNode: Record<string, ValidationIssue[]>;
}

export function useWorkflowValidation(nodes: Node[], edges: Edge[]): ValidationResult {
  return useMemo(() => {
    const issues: ValidationIssue[] = [];

    // Build a map of which inputs are connected
    const connectedInputs = new Map<string, Set<string>>();
    edges.forEach((edge) => {
      if (!edge.targetHandle) return;
      const inputIdx = parseInt(edge.targetHandle.split('-')[1]);
      const targetNode = nodes.find((n) => n.id === edge.target);
      if (targetNode) {
        const inputs = (targetNode.data as any).inputs || [];
        const inputName = inputs[inputIdx]?.name;
        if (inputName) {
          if (!connectedInputs.has(edge.target)) {
            connectedInputs.set(edge.target, new Set());
          }
          connectedInputs.get(edge.target)!.add(inputName);
        }
      }
    });

    // Check each node for validation issues
    nodes.forEach((node) => {
      const nodeData = node.data as any;
      const inputs = nodeData.inputs || [];
      const outputs = nodeData.outputs || [];
      const parameters = nodeData.parameters || {};

      // Check for missing required inputs
      inputs.forEach((input: any) => {
        if (!input.required) return; // Skip optional inputs

        const inputName = input.name;
        const isConnected = connectedInputs.get(node.id)?.has(inputName);
        const hasParameter = inputName in parameters && parameters[inputName] !== undefined && parameters[inputName] !== '';
        const hasDefault = input.default !== undefined && input.default !== null;

        if (!isConnected && !hasParameter && !hasDefault) {
          issues.push({
            nodeId: node.id,
            severity: 'error',
            message: `Missing required input: ${input.label || inputName}`,
            type: 'missing_input',
          });
        }
      });
    });

    // Group issues by node
    const issuesByNode: Record<string, ValidationIssue[]> = {};
    issues.forEach((issue) => {
      if (!issuesByNode[issue.nodeId]) {
        issuesByNode[issue.nodeId] = [];
      }
      issuesByNode[issue.nodeId].push(issue);
    });

    return {
      isValid: issues.filter((i) => i.severity === 'error').length === 0,
      issues,
      issuesByNode,
    };
  }, [nodes, edges]);
}
