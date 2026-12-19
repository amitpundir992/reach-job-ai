import { apiClient } from '../lib/api';
import {
  Resume,
  ResumeUploadResponse,
  ResumeListResponse,
  ResumeActivateResponse,
  ResumeAnalysis,
  ResumeAnalysisUpdateRequest,
} from '../types';

class ResumeService {
  /**
   * Upload a resume file
   */
  async uploadResume(file: File): Promise<ResumeUploadResponse> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await apiClient.post<ResumeUploadResponse>(
      '/api/v1/resumes/upload',
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    );

    return response.data;
  }

  /**
   * Get all resumes for the current user
   */
  async listResumes(params?: { skip?: number; limit?: number }): Promise<ResumeListResponse> {
    const response = await apiClient.get<ResumeListResponse>('/api/v1/resumes', {
      params,
    });

    return response.data;
  }

  /**
   * Get a specific resume by ID
   */
  async getResume(resumeId: string): Promise<Resume> {
    const response = await apiClient.get<Resume>(`/api/v1/resumes/${resumeId}`);
    return response.data;
  }

  /**
   * Download a resume file
   */
  async downloadResume(resumeId: string): Promise<Blob> {
    const response = await apiClient.get(`/api/v1/resumes/${resumeId}/download`, {
      responseType: 'blob',
    });

    return response.data;
  }

  /**
   * Activate a resume
   */
  async activateResume(resumeId: string): Promise<ResumeActivateResponse> {
    const response = await apiClient.patch<ResumeActivateResponse>(
      `/api/v1/resumes/${resumeId}/activate`
    );

    return response.data;
  }

  /**
   * Delete a resume
   */
  async deleteResume(resumeId: string): Promise<void> {
    await apiClient.delete(`/api/v1/resumes/${resumeId}`);
  }

  /**
   * Analyze a resume using AI
   */
  async analyzeResume(resumeId: string, forceReanalyze: boolean = false): Promise<ResumeAnalysis> {
    const response = await apiClient.post<ResumeAnalysis>(
      `/api/v1/resumes/${resumeId}/analyze`,
      null,
      {
        params: { force_reanalyze: forceReanalyze },
      }
    );

    return response.data;
  }

  /**
   * Get resume analysis
   */
  async getAnalysis(resumeId: string): Promise<ResumeAnalysis> {
    const response = await apiClient.get<ResumeAnalysis>(
      `/api/v1/resumes/${resumeId}/analysis`
    );

    return response.data;
  }

  /**
   * Update resume analysis with manual corrections
   */
  async updateAnalysis(
    resumeId: string,
    updates: ResumeAnalysisUpdateRequest
  ): Promise<ResumeAnalysis> {
    const response = await apiClient.patch<ResumeAnalysis>(
      `/api/v1/resumes/${resumeId}/analysis`,
      updates
    );

    return response.data;
  }
}

export const resumeService = new ResumeService();
