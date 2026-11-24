import { apiClient } from '../lib/api';

export interface Company {
  id: string;
  user_id: string;
  name: string;
  normalized_name: string;
  normalized_domain?: string;
  website?: string;
  description?: string;
  industry?: string;
  company_size?: string;
  headquarters?: string;
  country?: string;
  careers_url?: string;
  technologies?: Record<string, any>;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface CompanySource {
  id: string;
  company_id: string;
  provider: string;
  source_url?: string;
  external_id?: string;
  raw_metadata?: Record<string, any>;
  confidence_score?: number;
  discovered_at: string;
}

export interface CompanyDetail extends Company {
  sources: CompanySource[];
}

export interface CompanyListResponse {
  items: Company[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface CompanyCreateRequest {
  name: string;
  website?: string;
  description?: string;
  industry?: string;
  company_size?: string;
  headquarters?: string;
  country?: string;
  careers_url?: string;
  technologies?: Record<string, any>;
}

export interface CompanyUpdateRequest {
  name?: string;
  website?: string;
  description?: string;
  industry?: string;
  company_size?: string;
  headquarters?: string;
  country?: string;
  careers_url?: string;
  technologies?: Record<string, any>;
  is_active?: boolean;
}

class CompanyService {
  /**
   * List companies
   */
  async listCompanies(
    page: number = 1,
    pageSize: number = 50,
    search?: string,
    country?: string,
    isActive?: boolean
  ): Promise<CompanyListResponse> {
    const params = new URLSearchParams({
      page: page.toString(),
      page_size: pageSize.toString(),
    });

    if (search) params.append('search', search);
    if (country) params.append('country', country);
    if (isActive !== undefined) params.append('is_active', isActive.toString());

    const response = await apiClient.get<CompanyListResponse>(
      `/api/v1/companies?${params.toString()}`
    );
    return response.data;
  }

  /**
   * Get a specific company with sources
   */
  async getCompany(companyId: string): Promise<CompanyDetail> {
    const response = await apiClient.get<CompanyDetail>(`/api/v1/companies/${companyId}`);
    return response.data;
  }

  /**
   * Create a company manually
   */
  async createCompany(data: CompanyCreateRequest): Promise<Company> {
    const response = await apiClient.post<Company>('/api/v1/companies', data);
    return response.data;
  }

  /**
   * Update a company
   */
  async updateCompany(companyId: string, data: CompanyUpdateRequest): Promise<Company> {
    const response = await apiClient.patch<Company>(`/api/v1/companies/${companyId}`, data);
    return response.data;
  }

  /**
   * Delete a company
   */
  async deleteCompany(companyId: string): Promise<void> {
    await apiClient.delete(`/api/v1/companies/${companyId}`);
  }
}

export const companyService = new CompanyService();
