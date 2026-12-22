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

// Resume Analysis types
export interface SkillsAnalysis {
  languages: string[];
  frameworks: string[];
  databases: string[];
  tools: string[];
  cloud: string[];
  other: string[];
}

export interface WorkExperience {
  title: string;
  company: string;
  duration: string | null;
  responsibilities: string[];
}

export interface ProjectExperience {
  name: string;
  description: string;
  technologies: string[];
  outcomes: string | null;
}

export interface Education {
  degree: string;
  institution: string;
  year: string | null;
}

export interface ResumeAnalysis {
  id: string;
  resume_id: string;
  full_name: string | null;
  professional_headline: string | null;
  professional_summary: string | null;
  skills: SkillsAnalysis;
  experience: WorkExperience[];
  projects: ProjectExperience[];
  education: Education[];
  analysis_status: 'pending' | 'completed' | 'failed';
  analysis_error: string | null;
  analyzed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface ResumeAnalysisUpdateRequest {
  full_name?: string | null;
  professional_headline?: string | null;
  professional_summary?: string | null;
  skills?: Record<string, string[]>;
  experience?: Array<Record<string, any>>;
  projects?: Array<Record<string, any>>;
  education?: Array<Record<string, any>>;
}

// Job Matching types
export interface JobMatchRequest {
  job_title: string;
  company_name?: string | null;
  job_description: string;
}

export interface JobMatch {
  id: string;
  resume_id: string;
  user_id: string;
  job_title: string;
  company_name: string | null;
  job_description: string;
  required_skills: Record<string, string[]> | null;
  preferred_skills: Record<string, string[]> | null;
  required_experience_years: number | null;
  required_education: string | null;
  matched_required_skills: Record<string, string[]> | null;
  matched_preferred_skills: Record<string, string[]> | null;
  missing_required_skills: Record<string, string[]> | null;
  missing_preferred_skills: Record<string, string[]> | null;
  experience_match_analysis: string | null;
  education_match_analysis: string | null;
  required_skills_score: number;
  preferred_skills_score: number;
  experience_score: number;
  education_score: number;
  overall_match_score: number;
  recommendations: string | null;
  strengths: string[] | null;
  gaps: string[] | null;
  created_at: string;
  updated_at: string;
}

export interface JobMatchListResponse {
  items: JobMatch[];
  total: number;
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
