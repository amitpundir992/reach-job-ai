"""Email address and email discovery database models."""

import uuid
from datetime import datetime, timezone

import sqlalchemy as sa
from sqlalchemy import Boolean, DateTime, Enum, Float, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class EmailAddress(Base):
    """Email address model for discovered business emails."""

    __tablename__ = "email_addresses"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    normalized_email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    
    # Classification
    email_type: Mapped[str] = mapped_column(
        Enum(
            "business",
            "generic_business",
            "personal",
            "unknown",
            name="email_type_enum",
        ),
        nullable=False,
        default="unknown",
    )
    
    # Verification
    verification_status: Mapped[str] = mapped_column(
        Enum(
            "discovered",
            "syntax_valid",
            "domain_valid",
            "publicly_published",
            "unverified",
            "invalid",
            "verification_failed",
            name="email_verification_status_enum",
        ),
        nullable=False,
        default="discovered",
    )
    
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Relationships
    contact_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("contacts.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    company_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("companies.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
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
    contact: Mapped["Contact | None"] = relationship("Contact", back_populates="email_addresses")
    company: Mapped["Company | None"] = relationship("Company", back_populates="email_addresses")
    user: Mapped["User"] = relationship("User")
    sources: Mapped[list["EmailSource"]] = relationship(
        "EmailSource", back_populates="email_address", cascade="all, delete-orphan"
    )

    # Unique constraint: one email per user (users can't have duplicate emails)
    __table_args__ = (
        sa.UniqueConstraint("normalized_email", "user_id", name="uq_email_user"),
        sa.Index("ix_email_contact", "contact_id"),
        sa.Index("ix_email_company", "company_id"),
    )

    def __repr__(self) -> str:
        return f"<EmailAddress(id={self.id}, email={self.email}, status={self.verification_status})>"


class EmailSource(Base):
    """Email source model tracking discovery origins and evidence."""

    __tablename__ = "email_sources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email_address_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        sa.ForeignKey("email_addresses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    source_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_title: Mapped[str | None] = mapped_column(String(500), nullable=True)
    evidence_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    
    retrieved_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    # Relationships
    email_address: Mapped["EmailAddress"] = relationship("EmailAddress", back_populates="sources")

    def __repr__(self) -> str:
        return f"<EmailSource(id={self.id}, source_type={self.source_type}, email_id={self.email_address_id})>"
