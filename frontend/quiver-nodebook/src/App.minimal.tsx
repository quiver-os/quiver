import ReactFlow, { Background, Controls, MiniMap, BackgroundVariant } from 'reactflow';
import 'reactflow/dist/style.css';

function AppMinimal() {
  return (
    <div className="h-screen bg-dark-bg-primary flex flex-col">
      <div className="h-16 bg-gradient-brand flex items-center px-6">
        <h1 className="text-2xl font-bold text-white">Quiver Nodebook - Minimal Test</h1>
      </div>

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
  );
}

export default AppMinimal;
