import { useQuery } from '@tanstack/react-query';
import { quiverApi } from '../api/client';
import type { NodeDefinition } from '../types/workflow';

/**
 * Custom hook to fetch available node definitions from the API
 * Uses TanStack Query for caching and automatic refetching
 */
export function useAvailableNodes() {
  return useQuery({
    queryKey: ['availableNodes'],
    queryFn: async () => {
      const response = await quiverApi.getAvailableNodes();

      // Convert the nodes object to an array
      const nodesObj = response.nodes as any;
      const nodesArray: NodeDefinition[] = Object.entries(nodesObj).map(([id, nodeData]: [string, any]) => ({
        id,
        name: nodeData.display_name || id,
        category: nodeData.category || 'Other',
        description: nodeData.description,
        inputs: nodeData.inputs || [],
        outputs: nodeData.outputs || [],
        is_pure: nodeData.effects?.includes('pure') ?? true,
      }));

      return nodesArray;
    },
    staleTime: 5 * 60 * 1000, // Cache for 5 minutes
    refetchOnWindowFocus: false, // Don't refetch when window regains focus
  });
}

/**
 * Helper function to group nodes by category
 */
export function groupNodesByCategory(nodes: NodeDefinition[]): Record<string, NodeDefinition[]> {
  return nodes.reduce((acc, node) => {
    const category = node.category || 'Other';
    if (!acc[category]) {
      acc[category] = [];
    }
    acc[category].push(node);
    return acc;
  }, {} as Record<string, NodeDefinition[]>);
}
