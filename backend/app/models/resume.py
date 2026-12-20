"""Resume and resume analysis database models."""

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Enum, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Resume(Base):
    """Resume model for uploaded resume files."""

    __tablename__ = "resumes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # File metadata
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_type: Mapped[str] = mapped_column(
        Enum("pdf", "docx", "txt", name="resume_file_type"),
        nullable=False,
    )

    # Extracted content
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Parsing status
    parsing_status: Mapped[str] = mapped_column(
        Enum("pending", "success", "failed", name="resume_parsing_status"),
        nullable=False,
        default="pending",
    )
    parsing_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Active status
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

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
    user: Mapped["User"] = relationship("User", back_populates="resumes")
    analysis: Mapped["ResumeAnalysis"] = relationship(
        "ResumeAnalysis", back_populates="resume", uselist=False, cascade="all, delete-orphan"
    )
    job_matches: Mapped[list["JobMatch"]] = relationship(
        "JobMatch", back_populates="resume", cascade="all, delete-orphan"
    )

    # Indexes
    __table_args__ = (sa.Index("ix_resumes_user_active", "user_id", "is_active"),)

    def __repr__(self) -> str:
        return f"<Resume(id={self.id}, user_id={self.user_id}, filename={self.original_filename})>"
