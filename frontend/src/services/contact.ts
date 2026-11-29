import { apiClient } from '../lib/api';

// Contact Types
export interface Contact {
  id: string;
  full_name: string;
  normalized_name: string;
  current_title?: string;
  professional_summary?: string;
  linkedin_url?: string;
  professional_website?: string;
  location?: string;
  created_at: string;
  updated_at: string;
  sources: ContactSource[];
}

export interface ContactSource {
  id: string;
  source_type: string;
  source_url: string;
  source_title?: string;
  evidence_text?: string;
  confidence_score: number;
  retrieved_at: string;
}

export interface CompanyContact {
  id: string;
  company_id: string;
  contact_id: string;
  relationship_title: string;
  department?: string;
  relevance_score: number;
  verification_status: string;
  created_at: string;
  updated_at: string;
  contact: Contact;
}

export interface ContactListResponse {
  contacts: CompanyContact[];
  total: number;
  page: number;
  page_size: number;
}

export interface CompanyContactListResponse {
  contacts: CompanyContact[];
  total: number;
  page: number;
  page_size: number;
}

// Contact Research Types
export interface ContactResearchRequest {
  target_positions?: string[];
  research_sources?: string[];
  max_contacts?: number;
}

export interface ContactResearchRun {
  id: string;
  user_id: string;
  company_id: string;
  status: 'running' | 'completed' | 'failed';
  search_parameters: Record<string, any>;
  total_discovered: number;
  total_verified: number;
  started_at: string;
  completed_at?: string;
  error_message?: string;
}

export interface ContactResearchRunListResponse {
  runs: ContactResearchRun[];
  total: number;
  page: number;
  page_size: number;
}

// Contact Update Types
export interface ContactUpdateRequest {
  full_name?: string;
  current_title?: string;
  professional_summary?: string;
  linkedin_url?: string;
  professional_website?: string;
  location?: string;
}

export interface CompanyContactUpdateRequest {
  relationship_title?: string;
  department?: string;
  relevance_score?: number;
  verification_status?: string;
}

class ContactService {
  /**
   * List all contacts with filtering
   */
  async listContacts(params: {
    page?: number;
    page_size?: number;
    search?: string;
    title?: string;
    verification_status?: string;
    min_relevance?: number;
    company_id?: string;
  }): Promise<ContactListResponse> {
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.page_size) queryParams.append('page_size', params.page_size.toString());
    if (params.search) queryParams.append('search', params.search);
    if (params.title) queryParams.append('title', params.title);
    if (params.verification_status) queryParams.append('verification_status', params.verification_status);
    if (params.min_relevance !== undefined) queryParams.append('min_relevance', params.min_relevance.toString());
    if (params.company_id) queryParams.append('company_id', params.company_id);

    const response = await apiClient.get<ContactListResponse>(
      `/api/v1/contacts?${queryParams.toString()}`
    );
    return response.data;
  }

  /**
   * Get a specific contact by ID
   */
  async getContact(contactId: string): Promise<Contact> {
    const response = await apiClient.get<Contact>(`/api/v1/contacts/${contactId}`);
    return response.data;
  }

  /**
   * Update contact information
   */
  async updateContact(contactId: string, data: ContactUpdateRequest): Promise<Contact> {
    const response = await apiClient.patch<Contact>(`/api/v1/contacts/${contactId}`, data);
    return response.data;
  }

  /**
   * Delete a contact
   */
  async deleteContact(contactId: string): Promise<void> {
    await apiClient.delete(`/api/v1/contacts/${contactId}`);
  }

  /**
   * List contacts for a specific company
   */
  async listCompanyContacts(
    companyId: string,
    params: {
      page?: number;
      page_size?: number;
      min_relevance?: number;
      verification_status?: string;
    } = {}
  ): Promise<CompanyContactListResponse> {
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.page_size) queryParams.append('page_size', params.page_size.toString());
    if (params.min_relevance !== undefined) queryParams.append('min_relevance', params.min_relevance.toString());
    if (params.verification_status) queryParams.append('verification_status', params.verification_status);

    const response = await apiClient.get<CompanyContactListResponse>(
      `/api/v1/companies/${companyId}/contacts?${queryParams.toString()}`
    );
    return response.data;
  }

  /**
   * Initiate contact research for a company
   */
  async researchCompanyContacts(
    companyId: string,
    request: ContactResearchRequest = {}
  ): Promise<ContactResearchRun> {
    const response = await apiClient.post<ContactResearchRun>(
      `/api/v1/contacts/research/${companyId}`,
      request
    );
    return response.data;
  }

  /**
   * List contact research runs
   */
  async listResearchRuns(params: {
    page?: number;
    page_size?: number;
    company_id?: string;
  } = {}): Promise<ContactResearchRunListResponse> {
    const queryParams = new URLSearchParams();
    
    if (params.page) queryParams.append('page', params.page.toString());
    if (params.page_size) queryParams.append('page_size', params.page_size.toString());
    if (params.company_id) queryParams.append('company_id', params.company_id);

    const response = await apiClient.get<ContactResearchRunListResponse>(
      `/api/v1/contact-research/runs?${queryParams.toString()}`
    );
    return response.data;
  }

  /**
   * Get a specific research run
   */
  async getResearchRun(runId: string): Promise<ContactResearchRun> {
    const response = await apiClient.get<ContactResearchRun>(
      `/api/v1/contact-research/runs/${runId}`
    );
    return response.data;
  }
}

export const contactService = new ContactService();
