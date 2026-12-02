import axios from 'axios';
import {
  EmailAddress,
  EmailDiscoveryRequest,
  EmailDiscoveryResponse,
  EmailListResponse,
  EmailUpdateRequest,
} from '../types';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const emailApi = axios.create({
  baseURL: `${API_URL}/api/v1/emails`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
emailApi.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const emailService = {
  // Discover emails for a company
  async discoverCompanyEmails(
    companyId: string,
    request: EmailDiscoveryRequest = {}
  ): Promise<EmailDiscoveryResponse> {
    const response = await emailApi.post<EmailDiscoveryResponse>(
      `/research/company/${companyId}`,
      {
        max_emails: request.max_emails || 10,
      }
    );
    return response.data;
  },

  // Discover emails for a contact
  async discoverContactEmails(
    contactId: string,
    companyId?: string,
    request: EmailDiscoveryRequest = {}
  ): Promise<EmailDiscoveryResponse> {
    const params = companyId ? { company_id: companyId } : {};
    const response = await emailApi.post<EmailDiscoveryResponse>(
      `/research/contact/${contactId}`,
      {
        max_emails: request.max_emails || 5,
      },
      { params }
    );
    return response.data;
  },

  // List all emails with filters
  async listEmails(params: {
    page?: number;
    page_size?: number;
    search?: string;
    verification_status?: string;
    email_type?: string;
    contact_id?: string;
    company_id?: string;
    min_confidence?: number;
  } = {}): Promise<EmailListResponse> {
    const response = await emailApi.get<EmailListResponse>('', { params });
    return response.data;
  },

  // Get email by ID
  async getEmail(emailId: string): Promise<EmailAddress> {
    const response = await emailApi.get<EmailAddress>(`/${emailId}`);
    return response.data;
  },

  // Get emails for a contact
  async getContactEmails(
    contactId: string,
    page: number = 1,
    pageSize: number = 50
  ): Promise<EmailListResponse> {
    const response = await emailApi.get<EmailListResponse>(`/contact/${contactId}`, {
      params: { page, page_size: pageSize },
    });
    return response.data;
  },

  // Get emails for a company
  async getCompanyEmails(
    companyId: string,
    page: number = 1,
    pageSize: number = 50
  ): Promise<EmailListResponse> {
    const response = await emailApi.get<EmailListResponse>(`/company/${companyId}`, {
      params: { page, page_size: pageSize },
    });
    return response.data;
  },

  // Verify an email
  async verifyEmail(emailId: string): Promise<EmailAddress> {
    const response = await emailApi.post<EmailAddress>(`/${emailId}/verify`);
    return response.data;
  },

  // Update email
  async updateEmail(emailId: string, data: EmailUpdateRequest): Promise<EmailAddress> {
    const response = await emailApi.patch<EmailAddress>(`/${emailId}`, data);
    return response.data;
  },

  // Delete email
  async deleteEmail(emailId: string): Promise<void> {
    await emailApi.delete(`/${emailId}`);
  },
};
