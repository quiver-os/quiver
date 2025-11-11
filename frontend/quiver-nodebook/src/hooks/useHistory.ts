import { useState, useCallback, useRef } from 'react';
import type { Node, Edge } from 'reactflow';

interface HistoryState {
  nodes: Node[];
  edges: Edge[];
}

interface HistoryHook {
  undo: () => void;
  redo: () => void;
  takeSnapshot: (nodes: Node[], edges: Edge[]) => void;
  canUndo: boolean;
  canRedo: boolean;
  clear: () => void;
}

const MAX_HISTORY_SIZE = 50;

export function useHistory(): HistoryHook {
  const [past, setPast] = useState<HistoryState[]>([]);
  const [future, setFuture] = useState<HistoryState[]>([]);
  const [current, setCurrent] = useState<HistoryState | null>(null);

  // Use ref to track if we're applying a history change (to avoid recursive snapshots)
  const isApplyingHistory = useRef(false);

  const takeSnapshot = useCallback((nodes: Node[], edges: Edge[]) => {
    // Don't take snapshots while applying history
    if (isApplyingHistory.current) {
      return;
    }

    const newState: HistoryState = {
      nodes: JSON.parse(JSON.stringify(nodes)),
      edges: JSON.parse(JSON.stringify(edges)),
    };

    // If there's a current state, push it to the past
    if (current) {
      setPast((prev) => {
        const newPast = [...prev, current];
        // Limit history size
        if (newPast.length > MAX_HISTORY_SIZE) {
          return newPast.slice(1);
        }
        return newPast;
      });
    }

    setCurrent(newState);
    // Clear future when taking a new snapshot
    setFuture([]);
  }, [current]);

  const undo = useCallback(() => {
    if (past.length === 0) return null;

    isApplyingHistory.current = true;

    const previous = past[past.length - 1];
    const newPast = past.slice(0, -1);

    if (current) {
      setFuture((prev) => [...prev, current]);
    }

    setPast(newPast);
    setCurrent(previous);

    // Reset flag after snapshot debounce time (600ms > 500ms debounce)
    setTimeout(() => {
      isApplyingHistory.current = false;
    }, 600);

    return previous;
  }, [past, current]);

  const redo = useCallback(() => {
    if (future.length === 0) return null;

    isApplyingHistory.current = true;

    const next = future[future.length - 1];
    const newFuture = future.slice(0, -1);

    if (current) {
      setPast((prev) => [...prev, current]);
    }

    setFuture(newFuture);
    setCurrent(next);

    // Reset flag after snapshot debounce time (600ms > 500ms debounce)
    setTimeout(() => {
      isApplyingHistory.current = false;
    }, 600);

    return next;
  }, [future, current]);

  const clear = useCallback(() => {
    setPast([]);
    setFuture([]);
    setCurrent(null);
  }, []);

  return {
    undo,
    redo,
    takeSnapshot,
    canUndo: past.length > 0,
    canRedo: future.length > 0,
    clear,
  };
}
