import { memo, useState, useCallback } from 'react';
import { Handle, Position, type NodeProps, useStore, useNodes, useReactFlow } from 'reactflow';
import type { Port } from '../types/workflow';
import { useConnection } from '../context/ConnectionContext';
import { useValidation } from '../context/ValidationContext';

interface ExecutionState {
  status: 'success' | 'error';
  outputs?: any;
  inputs?: Record<string, any>;
  error?: string;
}

interface ValidationIssue {
  nodeId: string;
  severity: 'error' | 'warning';
  message: string;
  type: 'missing_input' | 'disconnected' | 'no_outputs';
}

interface QuiverNodeData {
  label: string;
  nodeType: string;
  inputs: Port[];
  outputs: Port[];
  is_pure: boolean;
  parameters?: Record<string, unknown>;
  executionState?: ExecutionState;
}

function QuiverNode({ data, selected, id }: NodeProps<QuiverNodeData>) {
  const { label, inputs, outputs, is_pure, nodeType } = data;

  // Get edges to determine which handles are connected
  const edges = useStore((state) => state.edges);

  // Get connection state for highlighting compatible handles
  const { connectionState } = useConnection();
  const nodes = useNodes();
  const { setNodes } = useReactFlow();

  // Get validation state from context
  const validation = useValidation();
  const validationIssues = validation.issuesByNode[id] || [];

  // Check if this is a constant node (single input, no connections)
  const isConstantNode = nodeType?.includes('Constant') && inputs.length === 1;

  // Check if any inputs are connected
  const hasConnectedInputs = edges.some((edge) => edge.target === id);

  // Update parameter value directly on the node
  const handleParameterChange = useCallback((paramName: string, value: any) => {
    setNodes((nds) =>
      nds.map((node) => {
        if (node.id === id) {
          return {
            ...node,
            data: {
              ...node.data,
              parameters: {
                ...node.data.parameters,
                [paramName]: value,
              },
              executionState: undefined, // Clear execution state when value changes
            },
          };
        }
        return node;
      })
    );
  }, [id, setNodes]);

  // Check if a specific handle is connected
  const isHandleConnected = (handleId: string, type: 'source' | 'target') => {
    return edges.some((edge) => {
      if (type === 'source') {
        return edge.source === id && edge.sourceHandle === handleId;
      } else {
        return edge.target === id && edge.targetHandle === handleId;
      }
    });
  };

  // Check if a handle is compatible with the current connection being dragged
  const isHandleCompatible = (port: Port, handleType: 'source' | 'target'): boolean | null => {
    // If not currently connecting, return null (no highlighting)
    if (!connectionState.nodeId || !connectionState.handleId || !connectionState.handleType) {
      return null;
    }

    // Can't connect a handle to itself
    if (connectionState.nodeId === id) {
      return false;
    }

    // Can only connect source to target and vice versa
    if (connectionState.handleType === handleType) {
      return false;
    }

    // Find the source node and port
    const sourceNode = nodes.find((n) => n.id === connectionState.nodeId);
    if (!sourceNode) return false;

    const sourceData = sourceNode.data as QuiverNodeData;
    const sourceHandleIdx = parseInt(connectionState.handleId.split('-')[1]);

    let sourcePort: Port | undefined;
    let targetPort: Port = port;

    if (connectionState.handleType === 'source') {
      // Dragging from a source (output), so this handle must be a target (input)
      sourcePort = sourceData.outputs[sourceHandleIdx];
    } else {
      // Dragging from a target (input), so this handle must be a source (output)
      sourcePort = sourceData.inputs[sourceHandleIdx];
      // Swap: when dragging from input, the current handle is the source
      [sourcePort, targetPort] = [targetPort, sourcePort];
    }

    if (!sourcePort) return false;

    // Check type compatibility
    const sourceType = sourcePort.type;
    const targetType = targetPort.type;

    return sourceType === targetType || sourceType === 'ANY' || targetType === 'ANY';
  };

  // Determine colors based on node purity
  const bgColor = is_pure ? 'bg-pure/10' : 'bg-effectful/10';
  const borderColor = is_pure
    ? 'border-pure'
    : 'border-effectful';
  const accentColor = is_pure ? 'text-pure' : 'text-effectful';
  const selectedRing = selected ? 'ring-2 ring-primary ring-offset-2 ring-offset-dark-bg-primary' : '';

  // Validation state visual indicators
  const hasErrors = validationIssues.some((issue) => issue.severity === 'error');
  const hasWarnings = validationIssues.some((issue) => issue.severity === 'warning');

  // Execution state visual indicators
  const executionState = data.executionState;
  let statusBorder = '';
  let statusBadge = null;

  // Prioritize execution state over validation state
  if (executionState) {
    if (executionState.status === 'success') {
      statusBorder = 'ring-2 ring-success ring-offset-1 ring-offset-dark-bg-primary';
      statusBadge = <span className="text-success text-xs">✓</span>;
    } else if (executionState.status === 'error') {
      statusBorder = 'ring-2 ring-error ring-offset-1 ring-offset-dark-bg-primary';
      statusBadge = <span className="text-error text-xs">✗</span>;
    }
  } else if (hasErrors) {
    statusBorder = 'ring-2 ring-error ring-offset-1 ring-offset-dark-bg-primary';
    statusBadge = <span className="text-error text-xs" title={validationIssues.filter(i => i.severity === 'error').map(i => i.message).join('\n')}>!</span>;
  } else if (hasWarnings) {
    statusBorder = 'ring-2 ring-warning ring-offset-1 ring-offset-dark-bg-primary';
    statusBadge = <span className="text-warning text-xs" title={validationIssues.filter(i => i.severity === 'warning').map(i => i.message).join('\n')}>⚠</span>;
  }

  return (
    <div
      className={`
        min-w-[180px] rounded-lg border-2
        ${bgColor} ${borderColor} ${selectedRing} ${statusBorder}
        bg-dark-bg-elevated backdrop-blur-sm
        shadow-lg transition-all duration-200
      `}
    >
      {/* Header */}
      <div className={`px-4 py-2 border-b ${borderColor} ${accentColor} font-semibold text-sm`}>
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {!is_pure && <span className="text-xs">⚡</span>}
            <span>{label}</span>
          </div>
          {statusBadge && <div>{statusBadge}</div>}
        </div>
      </div>

      {/* Inline constant value editor (for NumberConstant, TextConstant, etc.) */}
      {isConstantNode && !hasConnectedInputs && inputs[0] && (
        <div className="px-4 py-3 border-b border-dark-border">
          <div className="text-dark-text-tertiary text-xs mb-1.5">{inputs[0].label || inputs[0].name}</div>
          {inputs[0].type === 'NUMBER' || inputs[0].type === 'INT' ? (
            <input
              type="number"
              value={data.parameters?.[inputs[0].name] ?? inputs[0].default ?? 0}
              onChange={(e) => handleParameterChange(inputs[0].name, parseFloat(e.target.value) || 0)}
              className="nodrag w-full px-2 py-1.5 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm"
              step={inputs[0].step ?? (inputs[0].type === 'INT' ? 1 : 'any')}
              onClick={(e) => e.stopPropagation()}
            />
          ) : inputs[0].type === 'STRING' ? (
            inputs[0].multiline ? (
              <textarea
                value={data.parameters?.[inputs[0].name] ?? inputs[0].default ?? ''}
                onChange={(e) => handleParameterChange(inputs[0].name, e.target.value)}
                rows={2}
                className="nodrag w-full px-2 py-1.5 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm resize-none"
                onClick={(e) => e.stopPropagation()}
              />
            ) : (
              <input
                type="text"
                value={data.parameters?.[inputs[0].name] ?? inputs[0].default ?? ''}
                onChange={(e) => handleParameterChange(inputs[0].name, e.target.value)}
                className="nodrag w-full px-2 py-1.5 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm"
                onClick={(e) => e.stopPropagation()}
              />
            )
          ) : inputs[0].type === 'BOOLEAN' ? (
            <label className="flex items-center gap-2 cursor-pointer nodrag" onClick={(e) => e.stopPropagation()}>
              <input
                type="checkbox"
                checked={data.parameters?.[inputs[0].name] ?? inputs[0].default ?? false}
                onChange={(e) => handleParameterChange(inputs[0].name, e.target.checked)}
                className="w-4 h-4 rounded border-dark-border bg-dark-bg-primary text-primary"
              />
              <span className="text-dark-text-secondary text-sm">
                {data.parameters?.[inputs[0].name] ?? inputs[0].default ? 'True' : 'False'}
              </span>
            </label>
          ) : null}
        </div>
      )}

      {/* Inline output display */}
      {executionState?.status === 'success' && executionState.outputs && (
        <div className="px-4 py-2 border-b border-dark-border bg-success/5">
          <div className="text-success text-xs mb-1">Output:</div>
          <div className="text-dark-text-primary text-xs font-mono">
            {JSON.stringify(executionState.outputs)}
          </div>
        </div>
      )}

      {/* Inputs */}
      {inputs.length > 0 && !isConstantNode && (
        <div className="px-4 py-2 space-y-2">
          {inputs.map((input, idx) => {
            const handleId = `input-${idx}`;
            const isConnected = isHandleConnected(handleId, 'target');
            const compatible = isHandleCompatible(input, 'target');

            // Determine opacity and glow based on state
            let opacity = 0.6;
            let boxShadow = 'none';

            if (isConnected) {
              // Connected handles are bright with green glow
              opacity = 1;
              boxShadow = '0 0 8px rgba(5, 150, 105, 0.6)';
            } else if (compatible === true) {
              // Compatible handles during drag get cyan glow
              opacity = 1;
              boxShadow = '0 0 12px rgba(6, 182, 212, 0.8)';
            } else if (compatible === false) {
              // Incompatible handles are very dim
              opacity = 0.2;
            }

            return (
              <div key={handleId} className="relative flex items-center gap-3 pl-2">
                <Handle
                  type="target"
                  position={Position.Left}
                  id={handleId}
                  style={{
                    left: '-8px',
                    width: '12px',
                    height: '12px',
                    background: is_pure ? '#059669' : '#D97706',
                    border: '2px solid',
                    borderColor: is_pure ? '#047857' : '#B45309',
                    opacity,
                    boxShadow,
                  }}
                  className="transition-all"
                />
                <div className="text-xs">
                  <div className="text-dark-text-primary font-medium">{input.name}</div>
                  <div className="text-dark-text-tertiary text-[10px]">{input.type}</div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Outputs */}
      {outputs.length > 0 && (
        <div className="px-4 py-2 space-y-2 border-t border-dark-border">
          {outputs.map((output, idx) => {
            const handleId = `output-${idx}`;
            const isConnected = isHandleConnected(handleId, 'source');
            const compatible = isHandleCompatible(output, 'source');

            // Determine opacity and glow based on state
            let opacity = 0.6;
            let boxShadow = 'none';

            if (isConnected) {
              // Connected handles are bright with green glow
              opacity = 1;
              boxShadow = '0 0 8px rgba(5, 150, 105, 0.6)';
            } else if (compatible === true) {
              // Compatible handles during drag get cyan glow
              opacity = 1;
              boxShadow = '0 0 12px rgba(6, 182, 212, 0.8)';
            } else if (compatible === false) {
              // Incompatible handles are very dim
              opacity = 0.2;
            }

            return (
              <div key={handleId} className="relative flex items-center justify-end gap-3 pr-2">
                <div className="text-xs text-right">
                  <div className="text-dark-text-primary font-medium">{output.name}</div>
                  <div className="text-dark-text-tertiary text-[10px]">{output.type}</div>
                </div>
                <Handle
                  type="source"
                  position={Position.Right}
                  id={handleId}
                  style={{
                    right: '-8px',
                    width: '12px',
                    height: '12px',
                    background: is_pure ? '#059669' : '#D97706',
                    border: '2px solid',
                    borderColor: is_pure ? '#047857' : '#B45309',
                    opacity,
                    boxShadow,
                  }}
                  className="transition-all"
                />
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export default memo(QuiverNode);
