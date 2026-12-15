export interface User {
  id: string;
  email: string;
  full_name?: string;
  created_at: string;
}

export interface ApiError {
  detail: string;
  message?: string;
}

// Resume types
export interface Resume {
  id: string;
  user_id: string;
  original_filename: string;
  file_type: 'pdf' | 'docx' | 'txt';
  file_size: number;
  extracted_text: string | null;
  parsing_status: 'pending' | 'success' | 'failed';
  parsing_error: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ResumeUploadResponse {
  id: string;
  parsing_status: string;
  parsing_error: string | null;
  message: string;
}

export interface ResumeListResponse {
  items: Resume[];
  total: number;
  skip: number;
  limit: number;
}

export interface ResumeActivateResponse {
  id: string;
  is_active: boolean;
  message: string;
}

// Email types
export interface EmailSource {
  id: string;
  email_address_id: string;
  source_type: string;
  source_url: string;
  source_title?: string;
  evidence_text?: string;
  confidence_score: number;
  retrieved_at: string;
}

export interface EmailAddress {
  id: string;
  email: string;
  normalized_email: string;
  email_type: 'business' | 'generic_business' | 'personal' | 'unknown';
  verification_status: 'discovered' | 'syntax_valid' | 'domain_valid' | 'publicly_published' | 'unverified' | 'invalid' | 'verification_failed';
  confidence_score: number;
  is_primary: boolean;
  contact_id?: string;
  company_id?: string;
  created_at: string;
  updated_at: string;
  sources: EmailSource[];
}

export interface EmailDiscoveryRequest {
  max_emails?: number;
}

export interface EmailDiscoveryResponse {
  emails_discovered: number;
  emails_saved: number;
  emails: EmailAddress[];
}

export interface EmailListResponse {
  emails: EmailAddress[];
  total: number;
  page: number;
  page_size: number;
}

export interface EmailUpdateRequest {
  email?: string;
  email_type?: string;
  verification_status?: string;
  is_primary?: boolean;
}

