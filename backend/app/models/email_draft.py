"""Email draft database models."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict

import sqlalchemy as sa
from sqlalchemy import DateTime, Enum, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class EmailDraft(Base):
    """Email draft model for generated outreach emails."""

    __tablename__ = "email_drafts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Context references
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("companies.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    contact_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("contacts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    resume_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("resumes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    email_address_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("email_addresses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # Email content
    subject: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)

    # Generation parameters
    purpose: Mapped[str] = mapped_column(String(100), nullable=False)
    tone: Mapped[str] = mapped_column(String(50), nullable=False)
    custom_instructions: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Personalization metadata
    personalization_explanation: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    relevant_skills: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    evidence_used: Mapped[Dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # AI metadata
    ai_provider: Mapped[str] = mapped_column(String(50), nullable=False)
    ai_model: Mapped[str] = mapped_column(String(100), nullable=False)
    generation_status: Mapped[str] = mapped_column(
        Enum("generated", "edited", "regenerated", name="draft_generation_status"),
        nullable=False,
        default="generated",
    )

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
    user: Mapped["User"] = relationship("User")
    company: Mapped["Company | None"] = relationship("Company")
    contact: Mapped["Contact | None"] = relationship("Contact")
    resume: Mapped["Resume | None"] = relationship("Resume")
    email_address: Mapped["EmailAddress | None"] = relationship("EmailAddress")

    # Indexes
    __table_args__ = (
        sa.Index("ix_email_drafts_user_created", "user_id", "created_at"),
        sa.Index("ix_email_drafts_company", "company_id"),
        sa.Index("ix_email_drafts_contact", "contact_id"),
    )

    def __repr__(self) -> str:
        return f"<EmailDraft(id={self.id}, user_id={self.user_id}, subject={self.subject[:50]})>"
