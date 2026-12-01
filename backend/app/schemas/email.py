"""Email schemas for API requests and responses."""

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


# Email Source Schemas
class EmailSourceBase(BaseModel):
    """Base email source schema."""

    source_type: str
    source_url: str
    source_title: Optional[str] = None
    evidence_text: Optional[str] = None
    confidence_score: float


class EmailSourceOut(EmailSourceBase):
    """Email source output schema."""

    id: uuid.UUID
    email_address_id: uuid.UUID
    retrieved_at: datetime

    model_config = {"from_attributes": True}


# Email Address Schemas
class EmailAddressBase(BaseModel):
    """Base email address schema."""

    email: EmailStr


class EmailAddressCreate(EmailAddressBase):
    """Email address creation schema."""

    contact_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None


class EmailAddressUpdate(BaseModel):
    """Email address update schema."""

    email: Optional[EmailStr] = None
    email_type: Optional[str] = None
    verification_status: Optional[str] = None
    is_primary: Optional[bool] = None


class EmailAddressOut(EmailAddressBase):
    """Email address output schema."""

    id: uuid.UUID
    normalized_email: str
    email_type: str
    verification_status: str
    confidence_score: float
    is_primary: bool
    contact_id: Optional[uuid.UUID] = None
    company_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    sources: List[EmailSourceOut] = []

    model_config = {"from_attributes": True}


class EmailAddressListOut(BaseModel):
    """Email address list output schema."""

    emails: List[EmailAddressOut]
    total: int
    page: int
    page_size: int


# Email Discovery Schemas
class EmailDiscoveryRequest(BaseModel):
    """Email discovery request schema."""

    max_emails: int = Field(default=10, ge=1, le=50)


class EmailDiscoveryResponse(BaseModel):
    """Email discovery response schema."""

    emails_discovered: int
    emails_saved: int
    emails: List[EmailAddressOut]


# Email Verification Schemas
class EmailVerificationRequest(BaseModel):
    """Email verification request schema."""

    email: EmailStr


class EmailVerificationResponse(BaseModel):
    """Email verification response schema."""

    email: str
    normalized_email: str
    verification_status: str
    email_type: str
    confidence_score: float
    verification_details: dict
    errors: List[str] = []
