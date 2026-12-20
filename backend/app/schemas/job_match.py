"""Job matching schemas for request/response validation."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ============================================================================
# Request Schemas
# ============================================================================


class JobMatchRequest(BaseModel):
    """Request schema for creating a job match."""

    job_title: str = Field(..., min_length=1, max_length=500, description="Job title")
    company_name: str | None = Field(None, max_length=255, description="Company name (optional)")
    job_description: str = Field(
        ...,
        min_length=10,
        max_length=20000,
        description="Complete job description text",
    )

    model_config = {"extra": "forbid"}


# ============================================================================
# Structured Data Schemas
# ============================================================================


class SkillsCategoryMatch(BaseModel):
    """Skills match for a specific category."""

    matched: list[str] = Field(default_factory=list, description="Skills found in resume")
    missing: list[str] = Field(default_factory=list, description="Skills not found in resume")


class SkillsMatchDetail(BaseModel):
    """Detailed skills matching breakdown."""

    languages: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)
    frameworks: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)
    databases: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)
    tools: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)
    cloud: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)
    other: SkillsCategoryMatch = Field(default_factory=SkillsCategoryMatch)


class MatchScoreBreakdown(BaseModel):
    """Breakdown of match score components."""

    required_skills_score: int = Field(..., ge=0, le=100, description="Required skills match (0-100)")
    preferred_skills_score: int = Field(..., ge=0, le=100, description="Preferred skills match (0-100)")
    experience_score: int = Field(..., ge=0, le=100, description="Experience relevance (0-100)")
    education_score: int = Field(..., ge=0, le=100, description="Education match (0-100)")
    overall_match_score: int = Field(..., ge=0, le=100, description="Overall match score (0-100)")


# ============================================================================
# Response Schemas
# ============================================================================


class JobMatchResponse(BaseModel):
    """Complete job match response."""

    id: str
    resume_id: str
    user_id: str

    # Job details
    job_title: str
    company_name: str | None
    job_description: str

    # Requirements
    required_skills: dict[str, list[str]] | None
    preferred_skills: dict[str, list[str]] | None
    required_experience_years: int | None
    required_education: str | None

    # Match results
    matched_required_skills: dict[str, list[str]] | None
    matched_preferred_skills: dict[str, list[str]] | None
    missing_required_skills: dict[str, list[str]] | None
    missing_preferred_skills: dict[str, list[str]] | None

    experience_match_analysis: str | None
    education_match_analysis: str | None

    # Scores
    required_skills_score: int
    preferred_skills_score: int
    experience_score: int
    education_score: int
    overall_match_score: int

    # Recommendations
    recommendations: str | None
    strengths: list[str] | None
    gaps: list[str] | None

    created_at: datetime
    updated_at: datetime

    model_config = {
        "from_attributes": True,
        "json_encoders": {
            datetime: lambda v: v.isoformat() if v else None,
        },
    }

    @classmethod
    def model_validate(cls, obj):
        """Custom validation to handle UUID to string conversion."""
        if hasattr(obj, '__dict__'):
            # Convert SQLAlchemy model to dict
            data = {
                'id': str(obj.id),
                'resume_id': str(obj.resume_id),
                'user_id': str(obj.user_id),
                'job_title': obj.job_title,
                'company_name': obj.company_name,
                'job_description': obj.job_description,
                'required_skills': obj.required_skills,
                'preferred_skills': obj.preferred_skills,
                'required_experience_years': obj.required_experience_years,
                'required_education': obj.required_education,
                'matched_required_skills': obj.matched_required_skills,
                'matched_preferred_skills': obj.matched_preferred_skills,
                'missing_required_skills': obj.missing_required_skills,
                'missing_preferred_skills': obj.missing_preferred_skills,
                'experience_match_analysis': obj.experience_match_analysis,
                'education_match_analysis': obj.education_match_analysis,
                'required_skills_score': obj.required_skills_score,
                'preferred_skills_score': obj.preferred_skills_score,
                'experience_score': obj.experience_score,
                'education_score': obj.education_score,
                'overall_match_score': obj.overall_match_score,
                'recommendations': obj.recommendations,
                'strengths': obj.strengths,
                'gaps': obj.gaps,
                'created_at': obj.created_at,
                'updated_at': obj.updated_at,
            }
            return super().model_validate(data)
        return super().model_validate(obj)


class JobMatchListResponse(BaseModel):
    """List of job matches."""

    items: list[JobMatchResponse]
    total: int


class JobMatchSummary(BaseModel):
    """Lightweight summary of a job match (for lists)."""

    id: str
    resume_id: str
    job_title: str
    company_name: str | None
    overall_match_score: int
    created_at: datetime

    model_config = {"from_attributes": True}


# ============================================================================
# AI Provider Schemas (for validation)
# ============================================================================


class AIJobAnalysisResult(BaseModel):
    """Expected structure from AI job description analysis."""

    required_skills: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "languages": [],
            "frameworks": [],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
    )
    preferred_skills: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "languages": [],
            "frameworks": [],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
    )
    required_experience_years: int | None = None
    required_education: str | None = None

    model_config = {"extra": "ignore"}


class AIMatchAnalysisResult(BaseModel):
    """Expected structure from AI matching analysis."""

    experience_match_analysis: str | None = None
    education_match_analysis: str | None = None
    recommendations: str | None = None
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)

    model_config = {"extra": "ignore"}
