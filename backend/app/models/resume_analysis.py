"""Resume analysis database models."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict

import sqlalchemy as sa
from sqlalchemy import DateTime, Enum, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ResumeAnalysis(Base):
    """Resume analysis model for structured resume data."""

    __tablename__ = "resume_analyses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    resume_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("resumes.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Personal information
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    professional_headline: Mapped[str | None] = mapped_column(String(500), nullable=True)
    professional_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Structured data as JSON
    skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    experience: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    projects: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    education: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Analysis status
    analysis_status: Mapped[str] = mapped_column(
        Enum("pending", "completed", "failed", name="analysis_status_enum"),
        nullable=False,
        default="pending",
    )
    analysis_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    analyzed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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
    resume: Mapped["Resume"] = relationship("Resume", back_populates="analysis")
    user: Mapped["User"] = relationship("User")

    def __repr__(self) -> str:
        return f"<ResumeAnalysis(id={self.id}, resume_id={self.resume_id}, status={self.analysis_status})>"
