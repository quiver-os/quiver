import { useCallback, useRef, useMemo, useState, useEffect } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  addEdge,
  useNodesState,
  useEdgesState,
  BackgroundVariant,
  getNodesBounds,
  getViewportForBounds,
  type Connection,
  type Node,
  type Edge,
  type ReactFlowInstance,
  type NodeTypes,
  type OnConnectStart,
  type OnConnectEnd,
} from 'reactflow';
import { toPng } from 'html-to-image';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Play, Loader2, CheckCircle, AlertCircle, Undo, Redo, Menu, Workflow, HelpCircle, Grid3x3, Download } from 'lucide-react';
import 'reactflow/dist/style.css';
import { NodePalette } from './components/NodePalette';
import { Inspector } from './components/Inspector';
import { FileMenu } from './components/FileMenu';
import KeyboardShortcutsPanel from './components/KeyboardShortcutsPanel';
import QuiverNode from './components/QuiverNode';
import CommentNode from './components/CommentNode';
import type { NodeDefinition } from './types/workflow';
import { useExecuteWorkflow } from './hooks/useExecuteWorkflow';
import { ConnectionProvider, useConnection } from './context/ConnectionContext';
import { useWorkflowPersistence } from './hooks/useWorkflowPersistence';
import { useWorkflowValidation } from './hooks/useWorkflowValidation';
import { ValidationProvider } from './context/ValidationContext';
import { useHistory } from './hooks/useHistory';
import { autoLayoutNodes } from './utils/autoLayout';

const queryClient = new QueryClient();

let nodeIdCounter = 0;

function WorkflowEditor() {
  // Memoize node types to prevent React Flow warning
  const nodeTypes = useMemo<NodeTypes>(
    () => ({
      quiverNode: QuiverNode,
      comment: CommentNode,
    }),
    []
  );
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [selectedNode, setSelectedNode] = useState<Node | null>(null);
  const [executionTrace, setExecutionTrace] = useState<Record<string, any>>({});
  const [isFileMenuOpen, setIsFileMenuOpen] = useState(false);
  const [isShortcutsPanelOpen, setIsShortcutsPanelOpen] = useState(false);
  const [snapToGrid, setSnapToGrid] = useState(false);
  const [copiedNodes, setCopiedNodes] = useState<Node[]>([]);
  const reactFlowWrapper = useRef<HTMLDivElement>(null);
  const reactFlowInstance = useRef<ReactFlowInstance | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const { mutate: executeWorkflow, isPending, isError, isSuccess, data: executionResult, error: executionError, reset: resetExecutionState } = useExecuteWorkflow();
  const { setConnectionState } = useConnection();

  // Workflow persistence
  const { lastSaved, isSaving, loadFromLocalStorage, saveToFile, loadFromFile, clearWorkflow } = useWorkflowPersistence(nodes, edges);

  // Workflow validation
  const validation = useWorkflowValidation(nodes, edges);

  // History (undo/redo)
  const history = useHistory();

  // Helper to clear execution state
  const clearExecutionState = useCallback(() => {
    setExecutionTrace({});
    setNodes((nds) =>
      nds.map((node) => ({
        ...node,
        data: {
          ...node.data,
          executionState: undefined,
        },
      }))
    );
    resetExecutionState();
  }, [setNodes, resetExecutionState]);

  // Process execution trace when it arrives
  useEffect(() => {
    if (executionResult?.trace) {
      const traceMap: Record<string, any> = {};
      executionResult.trace.forEach((item: any) => {
        traceMap[item.node_id] = {
          status: item.status,
          outputs: item.outputs,
          inputs: item.inputs,
          error: item.error,
        };
      });
      setExecutionTrace(traceMap);

      // Update nodes with execution state
      setNodes((nds) =>
        nds.map((node) => ({
          ...node,
          data: {
            ...node.data,
            executionState: traceMap[node.id],
          },
        }))
      );

      // Auto-reset execute button after 5 seconds (but keep visualization)
      const timer = setTimeout(() => {
        resetExecutionState();
      }, 5000);

      return () => clearTimeout(timer);
    }
  }, [executionResult, setNodes, resetExecutionState]);

  // Load workflow from localStorage on mount
  useEffect(() => {
    const savedWorkflow = loadFromLocalStorage();
    if (savedWorkflow) {
      setNodes(savedWorkflow.nodes || []);
      setEdges(savedWorkflow.edges || []);

      // Update node counter to avoid ID conflicts
      const maxId = savedWorkflow.nodes.reduce((max, node) => {
        const match = node.id.match(/node-(\d+)/);
        if (match) {
          const id = parseInt(match[1]);
          return Math.max(max, id);
        }
        return max;
      }, 0);
      nodeIdCounter = maxId;
    }
  }, [loadFromLocalStorage, setNodes, setEdges]);

  // Take history snapshots when nodes or edges change (debounced)
  useEffect(() => {
    const timer = setTimeout(() => {
      if (nodes.length > 0 || edges.length > 0) {
        history.takeSnapshot(nodes, edges);
      }
    }, 500); // Debounce by 500ms

    return () => clearTimeout(timer);
  }, [nodes, edges, history]);

  // Undo handler
  const handleUndo = useCallback(() => {
    const previousState = history.undo();
    if (previousState) {
      setNodes(previousState.nodes);
      setEdges(previousState.edges);
      clearExecutionState();
    }
  }, [history, setNodes, setEdges, clearExecutionState]);

  // Redo handler
  const handleRedo = useCallback(() => {
    const nextState = history.redo();
    if (nextState) {
      setNodes(nextState.nodes);
      setEdges(nextState.edges);
      clearExecutionState();
    }
  }, [history, setNodes, setEdges, clearExecutionState]);

  // Copy selected nodes
  const handleCopy = useCallback(() => {
    const selectedNodes = nodes.filter((node) => node.selected);
    if (selectedNodes.length > 0) {
      setCopiedNodes(selectedNodes);
    }
  }, [nodes]);

  // Paste copied nodes
  const handlePaste = useCallback(() => {
    if (copiedNodes.length === 0) return;

    // Create new nodes with new IDs and offset positions
    const newNodes = copiedNodes.map((node) => ({
      ...node,
      id: `node-${++nodeIdCounter}`,
      position: {
        x: node.position.x + 50,
        y: node.position.y + 50,
      },
      selected: true,
      data: {
        ...node.data,
        executionState: undefined, // Clear execution state on paste
      },
    }));

    // Deselect all existing nodes
    setNodes((nds) =>
      nds.map((node) => ({ ...node, selected: false })).concat(newNodes)
    );

    // Update copied nodes for next paste (cascade effect)
    setCopiedNodes(newNodes);
  }, [copiedNodes, setNodes]);

  // Duplicate selected nodes
  const handleDuplicate = useCallback(() => {
    const selectedNodes = nodes.filter((node) => node.selected);
    if (selectedNodes.length === 0) return;

    // Create duplicates with new IDs and offset positions
    const newNodes = selectedNodes.map((node) => ({
      ...node,
      id: `node-${++nodeIdCounter}`,
      position: {
        x: node.position.x + 50,
        y: node.position.y + 50,
      },
      selected: true,
      data: {
        ...node.data,
        executionState: undefined, // Clear execution state on duplicate
      },
    }));

    // Deselect original nodes and add duplicates
    setNodes((nds) =>
      nds.map((node) => ({ ...node, selected: false })).concat(newNodes)
    );
  }, [nodes, setNodes]);

  // Add comment node
  const handleAddComment = useCallback(() => {
    if (!reactFlowInstance.current) return;

    // Get the center of the viewport
    const { x, y, zoom } = reactFlowInstance.current.getViewport();
    const centerX = (window.innerWidth / 2 - x) / zoom;
    const centerY = (window.innerHeight / 2 - y) / zoom;

    const newComment: Node = {
      id: `comment-${++nodeIdCounter}`,
      type: 'comment',
      position: { x: centerX - 100, y: centerY - 50 },
      data: {
        text: '',
      },
    };

    setNodes((nds) => nds.map((node) => ({ ...node, selected: false })).concat(newComment));
  }, [setNodes]);

  // Auto-layout nodes
  const handleAutoLayout = useCallback(() => {
    if (nodes.length === 0) return;

    const layoutedNodes = autoLayoutNodes(nodes, edges);
    setNodes(layoutedNodes);
  }, [nodes, edges, setNodes]);

  // Export workflow to PNG image
  const handleExportImage = useCallback(() => {
    if (!reactFlowWrapper.current || !reactFlowInstance.current) return;

    const nodesBounds = getNodesBounds(nodes);
    const viewport = getViewportForBounds(
      nodesBounds,
      1024,
      768,
      0.5,
      2,
      0.2 // padding
    );

    toPng(reactFlowWrapper.current.querySelector('.react-flow__viewport') as HTMLElement, {
      backgroundColor: '#0C0A1A',
      width: 1024,
      height: 768,
      style: {
        width: '1024px',
        height: '768px',
        transform: `translate(${viewport.x}px, ${viewport.y}px) scale(${viewport.zoom})`,
      },
    }).then((dataUrl) => {
      const a = document.createElement('a');
      a.setAttribute('download', 'quiver-workflow.png');
      a.setAttribute('href', dataUrl);
      a.click();
    });
  }, [nodes]);

  // Keyboard shortcuts for undo/redo/copy/paste/duplicate
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      // Escape key to close shortcuts panel (works anywhere)
      if (event.key === 'Escape') {
        if (isShortcutsPanelOpen) {
          event.preventDefault();
          setIsShortcutsPanelOpen(false);
          return;
        }
      }

      // Check if user is typing in an input field
      const target = event.target as HTMLElement;
      if (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA') {
        return;
      }

      // Help: Ctrl+? (or Cmd+? on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === '?') {
        event.preventDefault();
        setIsShortcutsPanelOpen(true);
      }

      // Undo: Ctrl+Z (or Cmd+Z on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'z' && !event.shiftKey) {
        event.preventDefault();
        handleUndo();
      }

      // Redo: Ctrl+Shift+Z or Ctrl+Y (or Cmd+Shift+Z / Cmd+Y on Mac)
      if ((event.ctrlKey || event.metaKey) && (event.shiftKey && event.key === 'z' || event.key === 'y')) {
        event.preventDefault();
        handleRedo();
      }

      // Copy: Ctrl+C (or Cmd+C on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'c') {
        event.preventDefault();
        handleCopy();
      }

      // Paste: Ctrl+V (or Cmd+V on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'v') {
        event.preventDefault();
        handlePaste();
      }

      // Duplicate: Ctrl+D (or Cmd+D on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'd') {
        event.preventDefault();
        handleDuplicate();
      }

      // Add Comment: Ctrl+/ (or Cmd+/ on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === '/') {
        event.preventDefault();
        handleAddComment();
      }

      // Auto-layout: Ctrl+L (or Cmd+L on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'l') {
        event.preventDefault();
        handleAutoLayout();
      }

      // Toggle grid snap: Ctrl+G (or Cmd+G on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'g') {
        event.preventDefault();
        setSnapToGrid((snap) => !snap);
      }

      // Export to image: Ctrl+E (or Cmd+E on Mac)
      if ((event.ctrlKey || event.metaKey) && event.key === 'e') {
        event.preventDefault();
        handleExportImage();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleUndo, handleRedo, handleCopy, handlePaste, handleDuplicate, handleAddComment, handleAutoLayout, handleExportImage, isShortcutsPanelOpen, setSnapToGrid]);

  // Handle node selection (single click just selects, doesn't open inspector)
  const onNodeClick = useCallback((_event: React.MouseEvent, node: Node) => {
    // Just select the node, don't open inspector
  }, []);

  // Handle node double-click (opens inspector)
  const onNodeDoubleClick = useCallback((_event: React.MouseEvent, node: Node) => {
    setSelectedNode(node);
  }, []);

  // Handle canvas click (deselect and close inspector)
  const onPaneClick = useCallback(() => {
    setSelectedNode(null);
  }, []);

  // Update node data from inspector
  const handleUpdateNode = useCallback((nodeId: string, data: any) => {
    clearExecutionState();
    setNodes((nds) =>
      nds.map((node) => {
        if (node.id === nodeId) {
          return { ...node, data };
        }
        return node;
      })
    );
    // Update selected node to reflect changes
    setSelectedNode((prev) => (prev && prev.id === nodeId ? { ...prev, data } : prev));
  }, [setNodes, clearExecutionState]);

  // Validate connection before it's created
  const isValidConnection = useCallback(
    (connection: Connection) => {
      if (!connection.sourceHandle || !connection.targetHandle) {
        return true; // Allow if handles aren't specified
      }

      const sourceNode = nodes.find((n) => n.id === connection.source);
      const targetNode = nodes.find((n) => n.id === connection.target);

      if (!sourceNode || !targetNode) {
        return false;
      }

      const sourceOutputIdx = parseInt(connection.sourceHandle.split('-')[1]);
      const targetInputIdx = parseInt(connection.targetHandle.split('-')[1]);

      const sourceOutput = (sourceNode.data as any).outputs?.[sourceOutputIdx];
      const targetInput = (targetNode.data as any).inputs?.[targetInputIdx];

      if (!sourceOutput || !targetInput) {
        return false;
      }

      const sourceType = sourceOutput.type;
      const targetType = targetInput.type;

      // Check type compatibility (exact match or ANY type allows connection)
      const typesMatch = sourceType === targetType;
      const sourceIsAny = sourceType === 'ANY';
      const targetIsAny = targetType === 'ANY';

      return typesMatch || sourceIsAny || targetIsAny;
    },
    [nodes]
  );

  const onConnect = useCallback(
    (params: Connection) => {
      // Clear execution state when workflow changes
      clearExecutionState();

      // Remove any existing connection to the same input (mathematical constraint: one input = one value)
      setEdges((eds) => {
        const filteredEdges = eds.filter(
          (edge) =>
            !(edge.target === params.target && edge.targetHandle === params.targetHandle)
        );
        return addEdge(params, filteredEdges);
      });
    },
    [setEdges, clearExecutionState]
  );

  // Delete selected nodes and edges with Delete or Backspace key
  const onNodesDelete = useCallback(
    (deleted: Node[]) => {
      console.log('Nodes deleted:', deleted);
      clearExecutionState();
    },
    [clearExecutionState]
  );

  const onEdgesDelete = useCallback(
    (deleted: Edge[]) => {
      console.log('Edges deleted:', deleted);
      clearExecutionState();
    },
    [clearExecutionState]
  );

  const onInit = useCallback((instance: ReactFlowInstance) => {
    reactFlowInstance.current = instance;
  }, []);

  // Handle connection start (user clicks on a handle to start dragging)
  const onConnectStart: OnConnectStart = useCallback(
    (_, { nodeId, handleId, handleType }) => {
      if (nodeId && handleId && handleType) {
        setConnectionState({ nodeId, handleId, handleType });
      }
    },
    [setConnectionState]
  );

  // Handle connection end (user releases the drag)
  const onConnectEnd: OnConnectEnd = useCallback(() => {
    setConnectionState({ nodeId: null, handleId: null, handleType: null });
  }, [setConnectionState]);

  // Handle file upload for loading workflow
  const handleFileUpload = useCallback(
    async (event: React.ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.[0];
      if (!file) return;

      try {
        const workflowData = await loadFromFile(file);
        setNodes(workflowData.nodes || []);
        setEdges(workflowData.edges || []);

        // Update node counter to avoid ID conflicts
        const maxId = workflowData.nodes.reduce((max, node) => {
          const match = node.id.match(/node-(\d+)/);
          if (match) {
            const id = parseInt(match[1]);
            return Math.max(max, id);
          }
          return max;
        }, 0);
        nodeIdCounter = maxId;

        // Clear history when loading a new workflow
        history.clear();

        // Clear the input so the same file can be loaded again
        if (fileInputRef.current) {
          fileInputRef.current.value = '';
        }
      } catch (error) {
        alert('Failed to load workflow: ' + (error instanceof Error ? error.message : 'Unknown error'));
      }
    },
    [loadFromFile, setNodes, setEdges, history]
  );

  // Handle new workflow (clear everything)
  const handleNewWorkflow = useCallback(() => {
    if (nodes.length > 0 || edges.length > 0) {
      if (!confirm('Create new workflow? This will clear the current workflow.')) {
        return;
      }
    }
    setNodes([]);
    setEdges([]);
    clearWorkflow();
    history.clear();
    nodeIdCounter = 0;
  }, [nodes.length, edges.length, setNodes, setEdges, clearWorkflow, history]);

  // Handle node drag from palette
  const onNodeDragStart = useCallback((_event: React.DragEvent, nodeDefinition: NodeDefinition) => {
    _event.dataTransfer.setData('application/reactflow', JSON.stringify(nodeDefinition));
    _event.dataTransfer.effectAllowed = 'move';
  }, []);

  // Handle drag over canvas
  const onDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = 'move';
  }, []);

  // Handle drop on canvas
  const onDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();

      const nodeDefinitionData = event.dataTransfer.getData('application/reactflow');
      if (!nodeDefinitionData || !reactFlowInstance.current) {
        return;
      }

      const nodeDefinition: NodeDefinition = JSON.parse(nodeDefinitionData);

      // screenToFlowPosition handles all coordinate transformations including wrapper offset
      const position = reactFlowInstance.current.screenToFlowPosition({
        x: event.clientX,
        y: event.clientY,
      });

      const newNode: Node = {
        id: `node-${++nodeIdCounter}`,
        type: 'quiverNode',
        position,
        data: {
          label: nodeDefinition.name,
          nodeType: nodeDefinition.id,
          inputs: nodeDefinition.inputs,
          outputs: nodeDefinition.outputs,
          is_pure: nodeDefinition.is_pure,
        },
      };

      clearExecutionState();
      setNodes((nds) => nds.concat(newNode));
    },
    [setNodes, clearExecutionState]
  );

  // Custom edge styling with selection feedback
  const defaultEdgeOptions = useMemo(
    () => ({
      animated: true,
      style: {
        stroke: '#8B5CF6',
        strokeWidth: 2,
      },
    }),
    []
  );

  // Custom edge styles for selected state with data labels
  const edgesWithStyles = useMemo(
    () =>
      edges.map((edge) => {
        // Try to get the data value flowing through this edge
        let dataLabel = '';
        if (edge.source && edge.sourceHandle && executionTrace[edge.source]) {
          const sourceOutputIdx = parseInt(edge.sourceHandle.split('-')[1]);
          const sourceData = executionTrace[edge.source];
          if (sourceData.outputs && sourceData.outputs[sourceOutputIdx] !== undefined) {
            const value = sourceData.outputs[sourceOutputIdx];
            // Format the value for display
            if (typeof value === 'string') {
              dataLabel = value.length > 20 ? `"${value.substring(0, 17)}..."` : `"${value}"`;
            } else if (typeof value === 'number') {
              dataLabel = value.toString();
            } else if (typeof value === 'boolean') {
              dataLabel = value ? 'true' : 'false';
            } else if (Array.isArray(value)) {
              dataLabel = `[${value.length} items]`;
            } else if (value === null) {
              dataLabel = 'null';
            } else if (typeof value === 'object') {
              dataLabel = '{...}';
            }
          }
        }

        return {
          ...edge,
          style: {
            ...edge.style,
            stroke: edge.selected ? '#06B6D4' : '#8B5CF6',
            strokeWidth: edge.selected ? 3 : 2,
            filter: edge.selected ? 'drop-shadow(0 0 8px rgba(6, 182, 212, 0.6))' : undefined,
          },
          animated: true,
          label: dataLabel,
          labelStyle: {
            fill: '#E9D5FF',
            fontSize: 11,
            fontWeight: 600,
            fontFamily: 'ui-monospace, monospace',
          },
          labelBgStyle: {
            fill: '#1E1B2E',
            fillOpacity: 0.9,
          },
          labelBgPadding: [4, 6],
          labelBgBorderRadius: 4,
        };
      }),
    [edges, executionTrace]
  );

  const handleExecute = useCallback(() => {
    if (nodes.length === 0) {
      alert('Cannot execute: No nodes in workflow');
      return;
    }

    // Check for validation errors
    const errors = validation.issues.filter((issue) => issue.severity === 'error');
    if (errors.length > 0) {
      const errorMessages = errors.map((e) => {
        const node = nodes.find((n) => n.id === e.nodeId);
        const nodeLabel = (node?.data as any)?.label || e.nodeId;
        return `• ${nodeLabel}: ${e.message}`;
      }).join('\n');

      const proceed = confirm(
        `Warning: Found ${errors.length} validation error(s):\n\n${errorMessages}\n\nExecute anyway?`
      );

      if (!proceed) {
        return;
      }
    }

    // Serialize workflow for backend API (Quiver Nodebook format)
    const workflowNodes: Record<string, any> = {};
    const workflowEdges: any[] = [];

    // Build nodes with their inputs
    nodes.forEach((node) => {
      const nodeData = node.data as any;
      const inputs: Record<string, any> = {};

      // Start with parameter values
      if (nodeData.parameters) {
        Object.assign(inputs, nodeData.parameters);
      }

      // Add default values for inputs that don't have parameters set
      nodeData.inputs?.forEach((input: any) => {
        if (!(input.name in inputs) && input.default !== undefined) {
          inputs[input.name] = input.default;
        }
      });

      workflowNodes[node.id] = {
        class_type: nodeData.nodeType,
        inputs,
        position: node.position,
      };
    });

    // Build edges - they define connections between nodes
    edges.forEach((edge) => {
      if (!edge.sourceHandle || !edge.targetHandle) return;

      const sourceOutputIdx = parseInt(edge.sourceHandle.split('-')[1]);
      const targetInputIdx = parseInt(edge.targetHandle.split('-')[1]);

      const sourceNode = nodes.find((n) => n.id === edge.source);
      const targetNode = nodes.find((n) => n.id === edge.target);

      if (sourceNode && targetNode) {
        const sourceOutputs = (sourceNode.data as any).outputs;
        const targetInputs = (targetNode.data as any).inputs;

        if (sourceOutputs[sourceOutputIdx] && targetInputs[targetInputIdx]) {
          const targetInputName = targetInputs[targetInputIdx].name;

          // Override the input value with a reference to the source node's output
          workflowNodes[edge.target].inputs[targetInputName] = [
            edge.source,
            sourceOutputIdx,
          ];

          // Also add to edges array for the backend
          workflowEdges.push({
            source: edge.source,
            source_output: sourceOutputIdx,
            target: edge.target,
            target_input: targetInputName,
          });
        }
      }
    });

    const workflow = {
      name: 'Quiver Workflow',
      nodes: workflowNodes,
      edges: workflowEdges,
    };

    console.log('Executing workflow:', JSON.stringify(workflow, null, 2));
    executeWorkflow(workflow as any);
  }, [nodes, edges, executeWorkflow, validation.issues]);

  return (
    <div className="h-screen bg-dark-bg-primary flex flex-col">
      {/* File Menu Sidebar */}
      <FileMenu
        isOpen={isFileMenuOpen}
        onClose={() => setIsFileMenuOpen(false)}
        onNewWorkflow={handleNewWorkflow}
        onSaveToFile={saveToFile}
        fileInputRef={fileInputRef}
        canSave={nodes.length > 0}
        lastSaved={lastSaved}
        isSaving={isSaving}
      />

      {/* Header with Quiver brand gradient */}
      <div className="h-16 bg-gradient-brand flex items-center justify-between px-6 shadow-lg">
        <div className="flex items-center gap-4">
          {/* Hamburger menu */}
          <button
            onClick={() => setIsFileMenuOpen(true)}
            className="flex items-center justify-center w-9 h-9 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all"
            title="File menu"
          >
            <Menu size={20} />
          </button>

          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-white/20 backdrop-blur-sm flex items-center justify-center text-white font-bold">
              Q
            </div>
            <h1 className="text-2xl font-bold text-white">
              Quiver Nodebook
            </h1>
          </div>

          {/* Undo/Redo */}
          <div className="flex items-center gap-2 pl-4 border-l border-white/20">
            <button
              onClick={handleUndo}
              disabled={!history.canUndo}
              className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all disabled:opacity-40 disabled:cursor-not-allowed text-sm"
              title="Undo (Ctrl+Z)"
            >
              <Undo size={16} />
            </button>
            <button
              onClick={handleRedo}
              disabled={!history.canRedo}
              className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all disabled:opacity-40 disabled:cursor-not-allowed text-sm"
              title="Redo (Ctrl+Shift+Z)"
            >
              <Redo size={16} />
            </button>
            <button
              onClick={handleAutoLayout}
              disabled={nodes.length === 0}
              className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all disabled:opacity-40 disabled:cursor-not-allowed text-sm"
              title="Auto-layout (Ctrl+L)"
            >
              <Workflow size={16} />
            </button>
            <button
              onClick={() => setSnapToGrid(!snapToGrid)}
              className={`flex items-center gap-1 px-2 py-1.5 rounded-lg text-white border transition-all text-sm ${
                snapToGrid
                  ? 'bg-primary/20 border-primary/40 hover:bg-primary/30'
                  : 'bg-white/10 border-white/20 hover:bg-white/20'
              }`}
              title={`Grid snap ${snapToGrid ? 'ON' : 'OFF'} (Ctrl+G)`}
            >
              <Grid3x3 size={16} />
            </button>
            <button
              onClick={handleExportImage}
              disabled={nodes.length === 0}
              className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all disabled:opacity-40 disabled:cursor-not-allowed text-sm"
              title="Export to image (Ctrl+E)"
            >
              <Download size={16} />
            </button>
            <button
              onClick={() => setIsShortcutsPanelOpen(true)}
              className="flex items-center gap-1 px-2 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-white border border-white/20 transition-all text-sm"
              title="Keyboard shortcuts (Ctrl+?)"
            >
              <HelpCircle size={16} />
            </button>
          </div>
        </div>

        {/* Hidden file input for loading workflows */}
        <input
          ref={fileInputRef}
          type="file"
          accept=".json"
          onChange={handleFileUpload}
          className="hidden"
        />

        <button
          onClick={handleExecute}
          disabled={isPending || nodes.length === 0}
          className={`
            flex items-center gap-2 px-4 py-2 rounded-lg border transition-all duration-200 font-medium
            ${isPending || nodes.length === 0
              ? 'bg-white/5 text-white/40 border-white/10 cursor-not-allowed'
              : isSuccess
              ? 'bg-success/20 hover:bg-success/30 text-success border-success/40'
              : isError
              ? 'bg-error/20 hover:bg-error/30 text-error border-error/40'
              : 'bg-white/10 hover:bg-white/20 text-white border-white/20'
            }
          `}
        >
          {isPending ? (
            <>
              <Loader2 size={18} className="animate-spin" />
              Executing...
            </>
          ) : isSuccess ? (
            <>
              <CheckCircle size={18} />
              Success
            </>
          ) : isError ? (
            <>
              <AlertCircle size={18} />
              Error
            </>
          ) : (
            <>
              <Play size={18} />
              Execute
            </>
          )}
        </button>
      </div>

      {/* Main content */}
      <div className="flex-1 flex overflow-hidden">
        {/* Node Palette Sidebar */}
        <NodePalette onNodeDragStart={onNodeDragStart} />

        {/* ReactFlow Canvas */}
        <div className="flex-1 relative h-full" ref={reactFlowWrapper}>
          <ValidationProvider validation={validation}>
            <ReactFlow
              nodes={nodes}
              edges={edgesWithStyles}
              nodeTypes={nodeTypes}
              defaultEdgeOptions={defaultEdgeOptions}
              onNodesChange={onNodesChange}
              onEdgesChange={onEdgesChange}
              onConnect={onConnect}
              isValidConnection={isValidConnection}
              onNodesDelete={onNodesDelete}
              onEdgesDelete={onEdgesDelete}
              onNodeClick={onNodeClick}
              onNodeDoubleClick={onNodeDoubleClick}
              onPaneClick={onPaneClick}
              onInit={onInit}
              onConnectStart={onConnectStart}
              onConnectEnd={onConnectEnd}
              onDrop={onDrop}
              onDragOver={onDragOver}
              deleteKeyCode={['Backspace', 'Delete']}
              snapToGrid={snapToGrid}
              snapGrid={[20, 20]}
              className="bg-dark-bg-primary"
            >
            <Background
              variant={BackgroundVariant.Dots}
              className="bg-dark-bg-primary"
              gap={16}
              size={1}
              color="#2E2848"
            />
            <Controls className="bg-dark-bg-secondary border-dark-border" />
            <MiniMap
              className="bg-dark-bg-secondary border border-dark-border"
              nodeColor="#8B5CF6"
              maskColor="rgba(12, 10, 26, 0.8)"
            />
          </ReactFlow>
          </ValidationProvider>

          {/* Empty state message */}
          {nodes.length === 0 && (
            <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
              <div className="text-center">
                <div className="text-dark-text-tertiary mb-2 text-lg">
                  No nodes yet
                </div>
                <div className="text-dark-text-tertiary/60 text-sm">
                  Drag nodes from the library to get started
                </div>
              </div>
            </div>
          )}

          {/* Execution Results Panel */}
          {(isSuccess || isError) && (
            <div className="absolute bottom-4 right-4 w-96 max-h-[400px] bg-dark-bg-elevated border border-dark-border rounded-lg shadow-2xl overflow-hidden">
              <div className={`px-4 py-3 border-b font-semibold flex items-center justify-between ${
                isSuccess
                  ? 'bg-success/10 border-success/30 text-success'
                  : 'bg-error/10 border-error/30 text-error'
              }`}>
                <div className="flex items-center gap-2">
                  {isSuccess ? <CheckCircle size={18} /> : <AlertCircle size={18} />}
                  <span>{isSuccess ? 'Execution Successful' : 'Execution Failed'}</span>
                </div>
                <button
                  onClick={() => {
                    // Close button would reset the mutation state, but for simplicity we just hide visually
                  }}
                  className="text-dark-text-tertiary hover:text-dark-text-primary transition-colors"
                >
                  ×
                </button>
              </div>
              <div className="p-4 overflow-y-auto scrollbar-dark max-h-[350px]">
                {isSuccess && executionResult && executionResult.result !== undefined && (
                  <div>
                    <div className="text-dark-text-secondary text-sm font-medium mb-2">Result:</div>
                    <pre className="text-dark-text-primary text-xs bg-dark-bg-primary p-3 rounded border border-dark-border overflow-x-auto">
                      {JSON.stringify(executionResult.result, null, 2)}
                    </pre>
                  </div>
                )}
                {isError && (
                  <div>
                    <div className="text-error text-sm font-medium mb-2">Error:</div>
                    <div className="text-dark-text-primary text-sm bg-dark-bg-primary p-3 rounded border border-error/30">
                      {executionError instanceof Error ? executionError.message : 'An unknown error occurred'}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Inspector Panel */}
        {selectedNode && (
          <Inspector
            selectedNode={selectedNode}
            edges={edges}
            onClose={() => setSelectedNode(null)}
            onUpdateNode={handleUpdateNode}
          />
        )}
      </div>

      {/* Keyboard Shortcuts Panel */}
      <KeyboardShortcutsPanel
        isOpen={isShortcutsPanelOpen}
        onClose={() => setIsShortcutsPanelOpen(false)}
      />
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConnectionProvider>
        <WorkflowEditor />
      </ConnectionProvider>
    </QueryClientProvider>
  );
}

export default App;
