import { apiClient } from '../lib/api';
import { JobMatch, JobMatchRequest, JobMatchListResponse } from '../types';

class JobMatchService {
  /**
   * Create a job match analysis for a resume
   */
  async createJobMatch(resumeId: string, jobData: JobMatchRequest): Promise<JobMatch> {
    const response = await apiClient.post<JobMatch>(
      `/api/v1/job-matches/resumes/${resumeId}/match`,
      jobData
    );

    return response.data;
  }

  /**
   * Get a specific job match by ID
   */
  async getJobMatch(matchId: string): Promise<JobMatch> {
    const response = await apiClient.get<JobMatch>(`/api/v1/job-matches/matches/${matchId}`);
    return response.data;
  }

  /**
   * List all job matches for a resume
   */
  async listResumeMatches(
    resumeId: string,
    params?: { skip?: number; limit?: number }
  ): Promise<JobMatchListResponse> {
    const response = await apiClient.get<JobMatchListResponse>(
      `/api/v1/job-matches/resumes/${resumeId}/matches`,
      { params }
    );

    return response.data;
  }

  /**
   * List all job matches for the current user
   */
  async listUserMatches(params?: {
    skip?: number;
    limit?: number;
  }): Promise<JobMatchListResponse> {
    const response = await apiClient.get<JobMatchListResponse>(
      `/api/v1/job-matches/matches`,
      { params }
    );

    return response.data;
  }

  /**
   * Delete a job match
   */
  async deleteJobMatch(matchId: string): Promise<void> {
    await apiClient.delete(`/api/v1/job-matches/matches/${matchId}`);
  }
}

export const jobMatchService = new JobMatchService();
