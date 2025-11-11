import { memo, useCallback } from 'react';
import { Handle, Position, type NodeProps, useReactFlow } from 'reactflow';
import { MessageSquare } from 'lucide-react';

interface CommentNodeData {
  text: string;
  color?: string;
}

function CommentNode({ data, selected, id }: NodeProps<CommentNodeData>) {
  const { setNodes } = useReactFlow();
  const color = data.color || '#FDE047'; // Default yellow

  const handleTextChange = useCallback((event: React.ChangeEvent<HTMLTextAreaElement>) => {
    setNodes((nds) =>
      nds.map((node) => {
        if (node.id === id) {
          return {
            ...node,
            data: {
              ...node.data,
              text: event.target.value,
            },
          };
        }
        return node;
      })
    );
  }, [id, setNodes]);

  return (
    <div
      className={`
        min-w-[200px] max-w-[300px] rounded-lg
        bg-opacity-10 backdrop-blur-sm
        border-2 transition-all duration-200
        ${selected ? 'ring-2 ring-primary ring-offset-2 ring-offset-dark-bg-primary' : ''}
      `}
      style={{
        backgroundColor: `${color}15`,
        borderColor: color,
      }}
    >
      {/* Header */}
      <div
        className="px-3 py-2 border-b flex items-center gap-2"
        style={{ borderColor: `${color}40` }}
      >
        <MessageSquare size={14} style={{ color }} />
        <span className="text-dark-text-secondary text-xs font-medium">Comment</span>
      </div>

      {/* Editable text area */}
      <div className="p-3">
        <textarea
          value={data.text || ''}
          onChange={handleTextChange}
          placeholder="Add a note..."
          className="nodrag w-full bg-transparent text-dark-text-primary text-sm resize-none focus:outline-none placeholder-dark-text-tertiary"
          rows={3}
          onClick={(e) => e.stopPropagation()}
        />
      </div>
    </div>
  );
}

export default memo(CommentNode);
