"""Job matching database models."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict

import sqlalchemy as sa
from sqlalchemy import DateTime, Integer, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class JobMatch(Base):
    """Job matching model for resume-to-job comparisons."""

    __tablename__ = "job_matches"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Job description input
    job_title: Mapped[str] = mapped_column(String(500), nullable=False)
    company_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    job_description: Mapped[str] = mapped_column(Text, nullable=False)

    # Extracted requirements (from AI)
    required_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    preferred_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    required_experience_years: Mapped[int | None] = mapped_column(Integer, nullable=True)
    required_education: Mapped[str | None] = mapped_column(String(255), nullable=True)
    
    # Match analysis results
    matched_required_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    matched_preferred_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    missing_required_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    missing_preferred_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    
    experience_match_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    education_match_analysis: Mapped[str | None] = mapped_column(Text, nullable=True)
    
    # Deterministic scores (0-100)
    required_skills_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    preferred_skills_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    experience_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    education_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    overall_match_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    
    # AI recommendations
    recommendations: Mapped[str | None] = mapped_column(Text, nullable=True)
    strengths: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    gaps: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)

    # Metadata
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    resume: Mapped["Resume"] = relationship("Resume", back_populates="job_matches")
    user: Mapped["User"] = relationship("User")

    # Indexes
    __table_args__ = (
        sa.Index("ix_job_matches_user_created", "user_id", "created_at"),
        sa.Index("ix_job_matches_resume_created", "resume_id", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<JobMatch(id={self.id}, resume_id={self.resume_id}, score={self.overall_match_score})>"
