import { useMutation } from '@tanstack/react-query';
import { quiverApi } from '../api/client';
import type { Workflow, ExecutionResponse } from '../types/workflow';

/**
 * Custom hook to execute a workflow
 * Uses TanStack Query mutation for handling async execution
 */
export function useExecuteWorkflow() {
  return useMutation({
    mutationFn: async (workflow: Workflow): Promise<ExecutionResponse> => {
      const response = await quiverApi.executeWorkflow({ workflow });
      return response;
    },
  });
}
