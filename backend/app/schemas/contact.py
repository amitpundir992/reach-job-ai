"""Contact-related Pydantic schemas."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl


# Contact Schemas
class ContactBase(BaseModel):
    """Base contact schema."""

    full_name: str = Field(..., max_length=255)
    current_title: Optional[str] = Field(None, max_length=255)
    professional_summary: Optional[str] = None
    linkedin_url: Optional[str] = Field(None, max_length=500)
    professional_website: Optional[str] = Field(None, max_length=500)
    location: Optional[str] = Field(None, max_length=255)


class ContactCreate(ContactBase):
    """Schema for creating a contact."""

    pass


class ContactUpdate(BaseModel):
    """Schema for updating a contact."""

    full_name: Optional[str] = Field(None, max_length=255)
    current_title: Optional[str] = Field(None, max_length=255)
    professional_summary: Optional[str] = None
    linkedin_url: Optional[str] = Field(None, max_length=500)
    professional_website: Optional[str] = Field(None, max_length=500)
    location: Optional[str] = Field(None, max_length=255)


class ContactSourceOut(BaseModel):
    """Contact source output schema."""

    id: uuid.UUID
    source_type: str
    source_url: str
    source_title: Optional[str]
    evidence_text: Optional[str]
    confidence_score: float
    retrieved_at: datetime

    model_config = {"from_attributes": True}


class ContactOut(ContactBase):
    """Contact output schema."""

    id: uuid.UUID
    normalized_name: str
    created_at: datetime
    updated_at: datetime
    sources: List[ContactSourceOut] = []

    model_config = {"from_attributes": True}


# Company Contact Schemas
class CompanyContactBase(BaseModel):
    """Base company-contact relationship schema."""

    relationship_title: str = Field(..., max_length=255)
    department: Optional[str] = Field(None, max_length=255)
    relevance_score: float = Field(default=0.5, ge=0.0, le=1.0)
    verification_status: str = Field(default="unverified")


class CompanyContactCreate(CompanyContactBase):
    """Schema for creating a company-contact relationship."""

    contact_id: uuid.UUID


class CompanyContactUpdate(BaseModel):
    """Schema for updating a company-contact relationship."""

    relationship_title: Optional[str] = Field(None, max_length=255)
    department: Optional[str] = Field(None, max_length=255)
    relevance_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    verification_status: Optional[str] = None


class CompanyContactOut(CompanyContactBase):
    """Company-contact relationship output schema."""

    id: uuid.UUID
    company_id: uuid.UUID
    contact_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    contact: ContactOut

    model_config = {"from_attributes": True}


class CompanyContactListOut(BaseModel):
    """Company-contact list with pagination."""

    contacts: List[CompanyContactOut]
    total: int
    page: int
    page_size: int


# Contact Research Schemas
class ContactResearchRequest(BaseModel):
    """Contact research request schema."""

    target_positions: Optional[List[str]] = Field(
        default=[
            "Founder",
            "Co-Founder",
            "CEO",
            "CTO",
            "Technical Director",
            "VP of Engineering",
            "Head of Engineering",
            "Engineering Manager",
            "Talent Acquisition Manager",
            "Technical Recruiter",
            "Hiring Manager",
        ]
    )
    research_sources: Optional[List[str]] = Field(
        default=["company_website", "about_page", "team_page", "leadership_page"]
    )
    max_contacts: int = Field(default=20, ge=1, le=100)


class ContactResearchRunOut(BaseModel):
    """Contact research run output schema."""

    id: uuid.UUID
    user_id: uuid.UUID
    company_id: uuid.UUID
    status: str
    search_parameters: Dict[str, Any]
    total_discovered: int
    total_verified: int
    started_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class ContactResearchRunListOut(BaseModel):
    """Contact research run list with pagination."""

    runs: List[ContactResearchRunOut]
    total: int
    page: int
    page_size: int


# Relevance Scoring Schema
class RelevanceScoreOut(BaseModel):
    """Relevance score output schema."""

    relevance_score: float = Field(..., ge=0.0, le=1.0)
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    explanation: str
    factors: Dict[str, Any]


# Contact List Filters
class ContactListFilters(BaseModel):
    """Contact list filter parameters."""

    search: Optional[str] = None
    title: Optional[str] = None
    verification_status: Optional[str] = None
    min_relevance: Optional[float] = Field(None, ge=0.0, le=1.0)
    company_id: Optional[uuid.UUID] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=50, ge=1, le=100)


class ContactListOut(BaseModel):
    """Contact list with pagination."""

    contacts: List[CompanyContactOut]
    total: int
    page: int
    page_size: int
