import type { Node, Edge } from 'reactflow';

interface LayoutNode {
  id: string;
  layer: number;
  incomingCount: number;
}

/**
 * Automatically layout nodes in a hierarchical fashion using topological sorting
 */
export function autoLayoutNodes(nodes: Node[], edges: Edge[]): Node[] {
  if (nodes.length === 0) return nodes;

  // Separate comment nodes from regular nodes
  const commentNodes = nodes.filter((n) => n.type === 'comment');
  const regularNodes = nodes.filter((n) => n.type !== 'comment');

  if (regularNodes.length === 0) return nodes;

  // Build adjacency list and incoming edge counts
  const adjacency = new Map<string, string[]>();
  const incomingCount = new Map<string, number>();

  regularNodes.forEach((node) => {
    adjacency.set(node.id, []);
    incomingCount.set(node.id, 0);
  });

  edges.forEach((edge) => {
    // Only process edges between regular nodes
    if (adjacency.has(edge.source) && adjacency.has(edge.target)) {
      adjacency.get(edge.source)!.push(edge.target);
      incomingCount.set(edge.target, (incomingCount.get(edge.target) || 0) + 1);
    }
  });

  // Assign layers using topological sorting
  const layers: string[][] = [];
  const nodeToLayer = new Map<string, number>();
  const queue: string[] = [];

  // Start with nodes that have no incoming edges (sources)
  regularNodes.forEach((node) => {
    if (incomingCount.get(node.id) === 0) {
      queue.push(node.id);
      nodeToLayer.set(node.id, 0);
    }
  });

  // If no sources found, just assign all to layer 0 (might be cyclic or disconnected)
  if (queue.length === 0) {
    regularNodes.forEach((node) => {
      nodeToLayer.set(node.id, 0);
    });
  } else {
    // Process nodes in topological order
    const processed = new Set<string>();

    while (queue.length > 0) {
      const current = queue.shift()!;
      processed.add(current);
      const currentLayer = nodeToLayer.get(current)!;

      // Ensure layer exists
      if (!layers[currentLayer]) {
        layers[currentLayer] = [];
      }
      layers[currentLayer].push(current);

      // Process neighbors
      const neighbors = adjacency.get(current) || [];
      neighbors.forEach((neighbor) => {
        // Decrease incoming count
        const newCount = (incomingCount.get(neighbor) || 0) - 1;
        incomingCount.set(neighbor, newCount);

        // Update layer to be one more than current
        const neighborCurrentLayer = nodeToLayer.get(neighbor) || 0;
        const newLayer = Math.max(neighborCurrentLayer, currentLayer + 1);
        nodeToLayer.set(neighbor, newLayer);

        // Add to queue if all incoming edges processed
        if (newCount === 0 && !processed.has(neighbor)) {
          queue.push(neighbor);
        }
      });
    }

    // Handle any remaining nodes (cycles or disconnected)
    regularNodes.forEach((node) => {
      if (!nodeToLayer.has(node.id)) {
        nodeToLayer.set(node.id, layers.length);
        if (!layers[layers.length]) {
          layers[layers.length] = [];
        }
        layers[layers.length].push(node.id);
      }
    });
  }

  // Assign positions
  const HORIZONTAL_SPACING = 300;
  const VERTICAL_SPACING = 150;
  const START_X = 100;
  const START_Y = 100;

  const positionedNodes = regularNodes.map((node) => {
    const layer = nodeToLayer.get(node.id) || 0;
    const layerNodes = layers[layer] || [node.id];
    const indexInLayer = layerNodes.indexOf(node.id);
    const layerHeight = layerNodes.length;

    return {
      ...node,
      position: {
        x: START_X + layer * HORIZONTAL_SPACING,
        y: START_Y + indexInLayer * VERTICAL_SPACING - (layerHeight * VERTICAL_SPACING) / 2,
      },
    };
  });

  // Keep comment nodes in their original positions
  return [...positionedNodes, ...commentNodes];
}
