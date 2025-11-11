import ReactFlow, { Background, Controls, MiniMap, BackgroundVariant } from 'reactflow';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import 'reactflow/dist/style.css';
import { NodePalette } from './components/NodePalette';

const queryClient = new QueryClient();

function WorkflowEditor() {
  const handleNodeDragStart = (event: React.DragEvent) => {
    console.log('Drag started', event);
  };

  return (
    <div className="h-screen bg-dark-bg-primary flex flex-col">
      <div className="h-16 bg-gradient-brand flex items-center px-6">
        <h1 className="text-2xl font-bold text-white">Quiver Nodebook - Step 2 (NodePalette)</h1>
      </div>

      <div className="flex-1 flex">
        <NodePalette onNodeDragStart={handleNodeDragStart} />

        <div className="flex-1">
          <ReactFlow
            nodes={[]}
            edges={[]}
            fitView
          >
            <Background variant={BackgroundVariant.Dots} />
            <Controls />
            <MiniMap />
          </ReactFlow>
        </div>
      </div>
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <WorkflowEditor />
    </QueryClientProvider>
  );
}

export default App;
