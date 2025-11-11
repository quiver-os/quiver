import { AlertCircle, Loader2, Search, ChevronDown, ChevronRight } from 'lucide-react';
import { useAvailableNodes, groupNodesByCategory } from '../hooks/useAvailableNodes';
import type { NodeDefinition } from '../types/workflow';
import { useState, useMemo } from 'react';

interface NodeCardProps {
  node: NodeDefinition;
  onDragStart: (event: React.DragEvent, node: NodeDefinition) => void;
}

function NodeCard({ node, onDragStart }: NodeCardProps) {
  // Determine color based on node purity
  const colorClass = node.is_pure
    ? 'border-pure/50 bg-pure/5'
    : 'border-effectful/50 bg-effectful/5';

  return (
    <div
      draggable
      onDragStart={(e) => onDragStart(e, node)}
      className={`
        p-3 rounded-lg border cursor-move
        transition-all duration-200
        hover:shadow-lg hover:scale-105
        ${colorClass}
      `}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex-1 min-w-0">
          <div className="text-dark-text-primary font-medium text-sm truncate">
            {node.name}
          </div>
          {node.description && (
            <div className="text-dark-text-tertiary text-xs mt-1 line-clamp-2">
              {node.description}
            </div>
          )}
        </div>
        {!node.is_pure && (
          <div className="text-effectful text-xs font-bold">⚡</div>
        )}
      </div>

      {/* Input/Output count */}
      <div className="flex gap-3 mt-2 text-dark-text-tertiary text-xs">
        <span>in: {node.inputs.length}</span>
        <span>out: {node.outputs.length}</span>
      </div>
    </div>
  );
}

interface NodePaletteProps {
  onNodeDragStart: (event: React.DragEvent, node: NodeDefinition) => void;
}

export function NodePalette({ onNodeDragStart }: NodePaletteProps) {
  const { data: nodes, isLoading, error } = useAvailableNodes();
  const [searchQuery, setSearchQuery] = useState('');
  const [collapsedCategories, setCollapsedCategories] = useState<Set<string>>(new Set());

  // Toggle category collapse state
  const toggleCategory = (category: string) => {
    setCollapsedCategories((prev) => {
      const next = new Set(prev);
      if (next.has(category)) {
        next.delete(category);
      } else {
        next.add(category);
      }
      return next;
    });
  };

  // Filter and group nodes based on search query
  const { groupedNodes, categories, totalMatchCount } = useMemo(() => {
    if (!nodes) return { groupedNodes: {}, categories: [], totalMatchCount: 0 };

    const query = searchQuery.toLowerCase().trim();

    // If no search query, return all nodes grouped
    if (!query) {
      const grouped = groupNodesByCategory(nodes);
      const cats = Object.keys(grouped).sort();
      return { groupedNodes: grouped, categories: cats, totalMatchCount: nodes.length };
    }

    // Filter nodes that match search query
    const matchingNodes = nodes.filter((node) => {
      const nameMatch = node.name.toLowerCase().includes(query);
      const descMatch = node.description?.toLowerCase().includes(query) ?? false;
      const categoryMatch = node.category.toLowerCase().includes(query);
      return nameMatch || descMatch || categoryMatch;
    });

    const grouped = groupNodesByCategory(matchingNodes);
    const cats = Object.keys(grouped).sort();
    return { groupedNodes: grouped, categories: cats, totalMatchCount: matchingNodes.length };
  }, [nodes, searchQuery]);

  // Loading state
  if (isLoading) {
    return (
      <div className="w-64 bg-dark-bg-secondary border-r border-dark-border flex items-center justify-center h-full">
        <div className="flex flex-col items-center gap-3 text-dark-text-tertiary">
          <Loader2 className="animate-spin" size={32} />
          <div className="text-sm">Loading nodes...</div>
        </div>
      </div>
    );
  }

  // Error state
  if (error) {
    return (
      <div className="w-64 bg-dark-bg-secondary border-r border-dark-border flex flex-col h-full">
        <div className="p-4">
          <h2 className="text-dark-text-primary font-semibold mb-4 text-lg">
            Node Library
          </h2>
          <div className="flex items-start gap-3 text-error p-3 bg-error/10 rounded-lg border border-error/30">
            <AlertCircle size={20} className="flex-shrink-0 mt-0.5" />
            <div>
              <div className="font-semibold text-sm mb-1">Failed to load nodes</div>
              <div className="text-xs text-dark-text-tertiary">
                Make sure the backend API is running on http://localhost:8000
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="w-64 bg-dark-bg-secondary border-r border-dark-border flex flex-col h-full">
      <div className="p-4 flex-shrink-0 space-y-3">
        <h2 className="text-dark-text-primary font-semibold text-lg">
          Node Library
        </h2>

        {/* Search input */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-dark-text-tertiary" size={16} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search nodes..."
            className="w-full pl-9 pr-3 py-2 bg-dark-bg-primary border border-dark-border rounded-lg text-dark-text-primary placeholder-dark-text-tertiary focus:outline-none focus:border-primary text-sm"
          />
        </div>

        {/* Result count */}
        {searchQuery && (
          <div className="text-dark-text-tertiary text-xs">
            {totalMatchCount} {totalMatchCount === 1 ? 'result' : 'results'}
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto scrollbar-dark px-4 pb-4">
        {/* Display nodes grouped by category */}
        <div className="space-y-3">
          {categories.length === 0 ? (
            <div className="text-dark-text-tertiary text-sm text-center py-8">
              {searchQuery ? 'No matching nodes found' : 'No nodes available'}
            </div>
          ) : (
            categories.map((category) => {
              const isCollapsed = collapsedCategories.has(category);
              const nodeCount = groupedNodes[category].length;

              return (
                <div key={category}>
                  {/* Collapsible category header */}
                  <button
                    onClick={() => toggleCategory(category)}
                    className="w-full flex items-center justify-between text-dark-text-secondary hover:text-dark-text-primary text-sm font-medium mb-2 uppercase tracking-wide transition-colors group"
                  >
                    <div className="flex items-center gap-2">
                      {isCollapsed ? (
                        <ChevronRight size={14} className="text-dark-text-tertiary group-hover:text-dark-text-secondary" />
                      ) : (
                        <ChevronDown size={14} className="text-dark-text-tertiary group-hover:text-dark-text-secondary" />
                      )}
                      <span>{category}</span>
                    </div>
                    <span className="text-dark-text-tertiary text-xs font-normal normal-case">
                      {nodeCount}
                    </span>
                  </button>

                  {/* Category contents */}
                  {!isCollapsed && (
                    <div className="space-y-2 ml-2">
                      {groupedNodes[category].map((node) => (
                        <NodeCard
                          key={node.id}
                          node={node}
                          onDragStart={onNodeDragStart}
                        />
                      ))}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
