import { apiClient } from '../lib/api';

export interface DiscoverySearchRequest {
  provider: string;
  technologies?: string[];
  locations?: string[];
  keywords?: string[];
  limit?: number;
}

export interface DiscoveryRun {
  id: string;
  user_id: string;
  status: string;
  provider: string;
  search_parameters: Record<string, any>;
  total_discovered: number;
  total_saved: number;
  started_at: string;
  completed_at?: string;
  error_message?: string;
}

export interface DiscoveryRunListResponse {
  items: DiscoveryRun[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

class DiscoveryService {
  /**
   * Execute a discovery search
   */
  async executeSearch(request: DiscoverySearchRequest): Promise<DiscoveryRun> {
    const response = await apiClient.post<DiscoveryRun>('/api/v1/discovery/search', request);
    return response.data;
  }

  /**
   * List discovery runs
   */
  async listRuns(
    page: number = 1,
    pageSize: number = 50,
    provider?: string,
    status?: string
  ): Promise<DiscoveryRunListResponse> {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    if (provider) params.append('provider', provider);
    if (status) params.append('status', status);

    const response = await apiClient.get<DiscoveryRunListResponse>(
      `/api/v1/discovery/runs?${params.toString()}`
    );
    return response.data;
  }

  /**
   * Get a specific discovery run
   */
  async getRun(runId: string): Promise<DiscoveryRun> {
    const response = await apiClient.get<DiscoveryRun>(`/api/v1/discovery/runs/${runId}`);
    return response.data;
  }
}

export const discoveryService = new DiscoveryService();
