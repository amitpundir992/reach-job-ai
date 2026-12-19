"""Resume analysis schemas for request/response validation."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


# ============================================================================
# Structured Data Schemas
# ============================================================================


class SkillsSchema(BaseModel):
    """Skills categorization schema."""

    languages: list[str] = Field(default_factory=list, description="Programming languages")
    frameworks: list[str] = Field(default_factory=list, description="Frameworks and libraries")
    databases: list[str] = Field(default_factory=list, description="Database technologies")
    tools: list[str] = Field(default_factory=list, description="Development tools")
    cloud: list[str] = Field(default_factory=list, description="Cloud platforms and services")
    other: list[str] = Field(default_factory=list, description="Other technical skills")


class WorkExperienceSchema(BaseModel):
    """Work experience entry schema."""

    title: str = Field(..., description="Job title")
    company: str = Field(..., description="Company name")
    duration: str | None = Field(None, description="Employment duration if explicitly stated")
    responsibilities: list[str] = Field(
        default_factory=list, description="Key responsibilities and achievements"
    )


class ProjectSchema(BaseModel):
    """Project entry schema."""

    name: str = Field(..., description="Project name")
    description: str = Field(..., description="Project description")
    technologies: list[str] = Field(default_factory=list, description="Technologies used")
    outcomes: str | None = Field(None, description="Project outcomes if explicitly stated")


class EducationSchema(BaseModel):
    """Education entry schema."""

    degree: str = Field(..., description="Degree or qualification")
    institution: str = Field(..., description="Educational institution")
    year: str | None = Field(None, description="Graduation year if explicitly stated")


# ============================================================================
# API Response Schemas
# ============================================================================


class ResumeAnalysisResponse(BaseModel):
    """Complete resume analysis response."""

    id: str
    resume_id: str
    full_name: str | None = None
    professional_headline: str | None = None
    professional_summary: str | None = None
    skills: SkillsSchema = Field(default_factory=SkillsSchema)
    experience: list[WorkExperienceSchema] = Field(default_factory=list)
    projects: list[ProjectSchema] = Field(default_factory=list)
    education: list[EducationSchema] = Field(default_factory=list)
    analysis_status: str
    analysis_error: str | None = None
    analyzed_at: datetime | None = None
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
                'full_name': obj.full_name,
                'professional_headline': obj.professional_headline,
                'professional_summary': obj.professional_summary,
                'skills': obj.skills or {},
                'experience': obj.experience or [],
                'projects': obj.projects or [],
                'education': obj.education or [],
                'analysis_status': obj.analysis_status,
                'analysis_error': obj.analysis_error,
                'analyzed_at': obj.analyzed_at,
                'created_at': obj.created_at,
                'updated_at': obj.updated_at,
            }
            return super().model_validate(data)
        return super().model_validate(obj)


class ResumeAnalysisUpdateRequest(BaseModel):
    """Request schema for updating analysis fields."""

    full_name: str | None = None
    professional_headline: str | None = None
    professional_summary: str | None = None
    skills: dict[str, list[str]] | None = None
    experience: list[dict[str, Any]] | None = None
    projects: list[dict[str, Any]] | None = None
    education: list[dict[str, Any]] | None = None

    model_config = {"extra": "forbid"}


# ============================================================================
# AI Provider Schemas (for validation)
# ============================================================================


class AIAnalysisResult(BaseModel):
    """Expected structure from AI provider."""

    full_name: str | None = None
    professional_headline: str | None = None
    professional_summary: str | None = None
    skills: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "languages": [],
            "frameworks": [],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
    )
    experience: list[dict[str, Any]] = Field(default_factory=list)
    projects: list[dict[str, Any]] = Field(default_factory=list)
    education: list[dict[str, Any]] = Field(default_factory=list)

    model_config = {"extra": "ignore"}
