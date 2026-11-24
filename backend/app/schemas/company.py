"""Company schemas for request/response validation."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, HttpUrl, field_validator


class CompanyBase(BaseModel):
    """Base company schema."""

    name: str = Field(..., min_length=1, max_length=255)
    website: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    industry: Optional[str] = Field(None, max_length=255)
    company_size: Optional[str] = Field(None, max_length=50)
    headquarters: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    careers_url: Optional[str] = Field(None, max_length=500)
    technologies: Optional[Dict[str, Any]] = None


class CompanyCreate(CompanyBase):
    """Schema for creating a company."""

    pass


class CompanyUpdate(BaseModel):
    """Schema for updating a company."""

    name: Optional[str] = Field(None, min_length=1, max_length=255)
    website: Optional[str] = Field(None, max_length=500)
    description: Optional[str] = None
    industry: Optional[str] = Field(None, max_length=255)
    company_size: Optional[str] = Field(None, max_length=50)
    headquarters: Optional[str] = Field(None, max_length=255)
    country: Optional[str] = Field(None, max_length=100)
    careers_url: Optional[str] = Field(None, max_length=500)
    technologies: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class CompanyResponse(CompanyBase):
    """Schema for company response."""

    id: uuid.UUID
    user_id: uuid.UUID
    normalized_name: str
    normalized_domain: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CompanySourceResponse(BaseModel):
    """Schema for company source response."""

    id: uuid.UUID
    company_id: uuid.UUID
    provider: str
    source_url: Optional[str]
    external_id: Optional[str]
    raw_metadata: Optional[Dict[str, Any]]
    confidence_score: Optional[float]
    discovered_at: datetime

    model_config = {"from_attributes": True}


class CompanyDetailResponse(CompanyResponse):
    """Schema for detailed company response with sources."""

    sources: List[CompanySourceResponse] = []

    model_config = {"from_attributes": True}


class CompanyListResponse(BaseModel):
    """Schema for paginated company list response."""

    items: List[CompanyResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DiscoverySearchRequest(BaseModel):
    """Schema for discovery search request."""

    provider: str = Field(..., min_length=1, max_length=50)
    technologies: Optional[List[str]] = Field(default=None, max_length=20)
    locations: Optional[List[str]] = Field(default=None, max_length=20)
    keywords: Optional[List[str]] = Field(default=None, max_length=10)
    limit: int = Field(default=50, ge=1, le=200)

    @field_validator("provider")
    @classmethod
    def validate_provider(cls, v: str) -> str:
        """Validate provider name."""
        allowed_providers = ["github", "hackernews", "jobfeed", "website"]
        if v.lower() not in allowed_providers:
            raise ValueError(
                f"Invalid provider. Must be one of: {', '.join(allowed_providers)}"
            )
        return v.lower()


class DiscoveryRunResponse(BaseModel):
    """Schema for discovery run response."""

    id: uuid.UUID
    user_id: uuid.UUID
    status: str
    provider: str
    search_parameters: Dict[str, Any]
    total_discovered: int
    total_saved: int
    started_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]

    model_config = {"from_attributes": True}


class DiscoveryRunListResponse(BaseModel):
    """Schema for paginated discovery run list response."""

    items: List[DiscoveryRunResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class DiscoveryRunItemResponse(BaseModel):
    """Schema for discovery run item response."""

    id: uuid.UUID
    discovery_run_id: uuid.UUID
    company_id: Optional[uuid.UUID]
    status: str
    processing_error: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
