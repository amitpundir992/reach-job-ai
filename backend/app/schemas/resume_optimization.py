"""Request and response schemas for job-specific resume optimization."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

SuggestionCategory = Literal["summary", "experience", "project", "skills"]
SuggestionDecision = Literal["pending", "accepted", "rejected"]


class ResumeOptimizationRequest(BaseModel):
    """Request to optimize an owned resume for an owned job match."""

    resume_id: uuid.UUID
    job_match_id: uuid.UUID

    model_config = {"extra": "forbid"}


class OptimizationSuggestionDraft(BaseModel):
    """AI-authored suggestion requiring quotes from the original resume."""

    category: Literal["summary", "experience", "project"]
    original_text: str
    optimized_text: str = Field(..., min_length=1, max_length=4000)
    rationale: str = Field(..., min_length=1, max_length=1000)
    evidence_quotes: list[str] = Field(..., min_length=1, max_length=5)

    model_config = {"extra": "forbid"}


class AIResumeOptimizationResult(BaseModel):
    """Expected structured response from the AI provider."""

    suggestions: list[OptimizationSuggestionDraft] = Field(default_factory=list, max_length=30)

    model_config = {"extra": "forbid"}


class OptimizationSuggestion(BaseModel):
    """A persisted suggestion and the user's decision for it."""

    id: str
    category: SuggestionCategory
    original_text: str
    optimized_text: str
    rationale: str
    evidence_quotes: list[str]
    decision: SuggestionDecision = "pending"


class MissingKeyword(BaseModel):
    """Job keyword whose presence was or was not evidenced by the resume."""

    keyword: str
    status: Literal["present", "not_in_resume"]
    evidence_quote: str | None = None


class ResumeOptimizationResponse(BaseModel):
    """Persisted optimization result."""

    id: str
    resume_id: str
    job_match_id: str
    suggestions: list[OptimizationSuggestion]
    missing_keywords: list[MissingKeyword]
    created_at: datetime
    updated_at: datetime


class SuggestionDecisionRequest(BaseModel):
    """Request to accept or reject an individual suggestion."""

    decision: Literal["accepted", "rejected"]

    model_config = {"extra": "forbid"}
