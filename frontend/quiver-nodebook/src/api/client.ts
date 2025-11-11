import axios from 'axios';
import type { NodesResponse, ExecutionRequest, ExecutionResponse } from '../types/workflow';

// API base URL - defaults to localhost:8000 for development
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance with base configuration
const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// API endpoints
export const quiverApi = {
  // Fetch available node definitions
  async getAvailableNodes(): Promise<NodesResponse> {
    const response = await apiClient.get<NodesResponse>('/api/nodes');
    return response.data;
  },

  // Execute a workflow
  async executeWorkflow(request: ExecutionRequest): Promise<ExecutionResponse> {
    const response = await apiClient.post<ExecutionResponse>('/api/execute', request);
    return response.data;
  },

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    const response = await apiClient.get<{ status: string }>('/health');
    return response.data;
  },
};

export default quiverApi;
