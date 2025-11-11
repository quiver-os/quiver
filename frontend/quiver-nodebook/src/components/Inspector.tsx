import { X, Plug } from 'lucide-react';
import type { Node, Edge } from 'reactflow';
import type { Port } from '../types/workflow';

interface InspectorProps {
  selectedNode: Node | null;
  edges: Edge[];
  onClose: () => void;
  onUpdateNode: (nodeId: string, data: any) => void;
}

export function Inspector({ selectedNode, edges, onClose, onUpdateNode }: InspectorProps) {
  if (!selectedNode) return null;

  const nodeData = selectedNode.data as any;
  const inputs = nodeData.inputs || [];
  const executionState = nodeData.executionState;

  // Find which inputs have incoming connections
  const getConnectedInputs = () => {
    const connected = new Set<string>();
    edges.forEach((edge) => {
      if (edge.target === selectedNode.id && edge.targetHandle) {
        // Extract input index from targetHandle (format: "input-0", "input-1", etc.)
        const inputIdx = parseInt(edge.targetHandle.split('-')[1]);
        if (!isNaN(inputIdx) && inputs[inputIdx]) {
          connected.add(inputs[inputIdx].name);
        }
      }
    });
    return connected;
  };

  const connectedInputs = getConnectedInputs();

  const handleInputChange = (inputName: string, value: any) => {
    const updatedData = {
      ...nodeData,
      parameters: {
        ...nodeData.parameters,
        [inputName]: value,
      },
    };
    onUpdateNode(selectedNode.id, updatedData);
  };

  const renderInputField = (input: Port) => {
    const currentValue = nodeData.parameters?.[input.name] ?? input.default;

    switch (input.type) {
      case 'NUMBER':
      case 'INT':
        return (
          <input
            type="number"
            value={currentValue ?? ''}
            onChange={(e) => handleInputChange(input.name, parseFloat(e.target.value) || 0)}
            min={input.min ?? undefined}
            max={input.max ?? undefined}
            step={input.step ?? (input.type === 'INT' ? 1 : 'any')}
            className="w-full px-3 py-2 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm"
            placeholder={input.placeholder || ''}
          />
        );

      case 'STRING':
        if (input.multiline) {
          return (
            <textarea
              value={currentValue ?? ''}
              onChange={(e) => handleInputChange(input.name, e.target.value)}
              rows={3}
              className="w-full px-3 py-2 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm resize-none"
              placeholder={input.placeholder || ''}
            />
          );
        }
        return (
          <input
            type="text"
            value={currentValue ?? ''}
            onChange={(e) => handleInputChange(input.name, e.target.value)}
            className="w-full px-3 py-2 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm"
            placeholder={input.placeholder || ''}
          />
        );

      case 'BOOLEAN':
        return (
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={currentValue ?? false}
              onChange={(e) => handleInputChange(input.name, e.target.checked)}
              className="w-4 h-4 rounded border-dark-border bg-dark-bg-primary text-primary focus:ring-2 focus:ring-primary focus:ring-offset-0"
            />
            <span className="text-dark-text-secondary text-sm">
              {currentValue ? 'True' : 'False'}
            </span>
          </label>
        );

      default:
        return (
          <input
            type="text"
            value={currentValue ?? ''}
            onChange={(e) => handleInputChange(input.name, e.target.value)}
            className="w-full px-3 py-2 bg-dark-bg-primary border border-dark-border rounded text-dark-text-primary focus:outline-none focus:border-primary text-sm"
            placeholder={input.placeholder || ''}
          />
        );
    }
  };

  return (
    <div className="w-80 bg-dark-bg-secondary border-l border-dark-border flex flex-col h-full">
      {/* Header */}
      <div className="p-4 border-b border-dark-border flex items-center justify-between flex-shrink-0">
        <h2 className="text-dark-text-primary font-semibold text-lg">Inspector</h2>
        <button
          onClick={onClose}
          className="text-dark-text-tertiary hover:text-dark-text-primary transition-colors"
        >
          <X size={20} />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto scrollbar-dark p-4">
        {/* Node Info */}
        <div className="mb-6">
          <div className="text-dark-text-secondary text-xs uppercase tracking-wide mb-2">
            Node Type
          </div>
          <div className="text-dark-text-primary font-medium">{nodeData.label}</div>
          {nodeData.description && (
            <div className="text-dark-text-tertiary text-sm mt-1">{nodeData.description}</div>
          )}
        </div>

        {/* Parameters */}
        {inputs.length > 0 && (
          <div>
            <div className="text-dark-text-secondary text-xs uppercase tracking-wide mb-3">
              Parameters
            </div>
            <div className="space-y-4">
              {inputs.map((input: Port) => {
                const isConnected = connectedInputs.has(input.name);

                if (isConnected) {
                  // Show connected inputs as read-only
                  return (
                    <div key={input.name} className="opacity-60">
                      <label className="block mb-1.5">
                        <span className="text-dark-text-primary text-sm font-medium flex items-center gap-2">
                          <Plug size={14} className="text-accent" />
                          {input.label || input.name}
                        </span>
                        <span className="block text-dark-text-tertiary text-xs mt-0.5">
                          Connected from another node
                        </span>
                      </label>
                      <div className="w-full px-3 py-2 bg-dark-bg-tertiary border border-dark-border rounded text-dark-text-tertiary text-sm cursor-not-allowed">
                        Value from connection
                      </div>
                    </div>
                  );
                }

                return (
                  <div key={input.name}>
                    <label className="block mb-1.5">
                      <span className="text-dark-text-primary text-sm font-medium">
                        {input.label || input.name}
                        {!input.required && (
                          <span className="text-dark-text-tertiary text-xs ml-1">(optional)</span>
                        )}
                      </span>
                      {input.tooltip && (
                        <span className="block text-dark-text-tertiary text-xs mt-0.5">
                          {input.tooltip}
                        </span>
                      )}
                    </label>
                    {renderInputField(input)}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {inputs.length === 0 && (
          <div className="text-dark-text-tertiary text-sm text-center py-8">
            This node has no configurable parameters
          </div>
        )}

        {/* Execution Results */}
        {executionState && (
          <div className="mt-6">
            <div className="text-dark-text-secondary text-xs uppercase tracking-wide mb-3">
              Execution Results
            </div>

            {executionState.status === 'success' && executionState.outputs && (
              <div className="bg-success/10 border border-success/30 rounded-lg p-3">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-success text-sm font-semibold">✓ Success</span>
                </div>
                <div className="text-dark-text-secondary text-xs mb-1">Outputs:</div>
                <pre className="text-dark-text-primary text-xs bg-dark-bg-primary p-2 rounded border border-dark-border overflow-x-auto">
                  {JSON.stringify(executionState.outputs, null, 2)}
                </pre>
              </div>
            )}

            {executionState.status === 'error' && (
              <div className="bg-error/10 border border-error/30 rounded-lg p-3">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-error text-sm font-semibold">✗ Error</span>
                </div>
                <div className="text-dark-text-secondary text-xs mb-1">Message:</div>
                <div className="text-error text-xs bg-dark-bg-primary p-2 rounded border border-error/30">
                  {executionState.error || 'Unknown error'}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
