"""Resume schemas for request/response validation."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class ResumeBase(BaseModel):
    """Base resume schema."""

    original_filename: str
    file_type: str
    file_size: int


class ResumeUploadResponse(BaseModel):
    """Schema for resume upload response."""

    id: uuid.UUID
    parsing_status: str
    parsing_error: str | None = None
    message: str


class ResumeResponse(BaseModel):
    """Schema for resume response."""

    id: uuid.UUID
    user_id: uuid.UUID
    original_filename: str
    file_type: str
    file_size: int
    extracted_text: str | None
    parsing_status: str
    parsing_error: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ResumeListResponse(BaseModel):
    """Schema for resume list response."""

    items: list[ResumeResponse]
    total: int
    skip: int
    limit: int


class ResumeActivateResponse(BaseModel):
    """Schema for resume activation response."""

    id: uuid.UUID
    is_active: bool
    message: str
