"""Email repository for database operations."""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.logging import get_logger
from app.models.email import EmailAddress, EmailSource
from app.utils.email_validation import normalize_email

logger = get_logger(__name__)


class EmailRepository:
    """Repository for email address operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        email: str,
        normalized_email: str,
        user_id: uuid.UUID,
        contact_id: Optional[uuid.UUID] = None,
        company_id: Optional[uuid.UUID] = None,
        email_type: str = "unknown",
        verification_status: str = "discovered",
        confidence_score: float = 0.5,
        is_primary: bool = False,
    ) -> EmailAddress:
        """Create a new email address."""
        email_address = EmailAddress(
            email=email,
            normalized_email=normalized_email,
            user_id=user_id,
            contact_id=contact_id,
            company_id=company_id,
            email_type=email_type,
            verification_status=verification_status,
            confidence_score=confidence_score,
            is_primary=is_primary,
        )
        self.db.add(email_address)
        self.db.commit()
        self.db.refresh(email_address)
        return email_address

    def get_by_id(self, email_id: uuid.UUID, user_id: uuid.UUID) -> Optional[EmailAddress]:
        """Get email by ID with user isolation."""
        stmt = (
            select(EmailAddress)
            .where(and_(EmailAddress.id == email_id, EmailAddress.user_id == user_id))
            .options(joinedload(EmailAddress.sources))
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def get_by_id_with_relations(
        self, email_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[EmailAddress]:
        """Get email by ID with all relationships loaded."""
        stmt = (
            select(EmailAddress)
            .where(and_(EmailAddress.id == email_id, EmailAddress.user_id == user_id))
            .options(
                joinedload(EmailAddress.sources),
                joinedload(EmailAddress.contact),
                joinedload(EmailAddress.company),
            )
        )
        return self.db.execute(stmt).unique().scalar_one_or_none()

    def find_by_email(
        self, email: str, user_id: uuid.UUID
    ) -> Optional[EmailAddress]:
        """Find email address by normalized email and user."""
        normalized = normalize_email(email)
        stmt = select(EmailAddress).where(
            and_(
                EmailAddress.normalized_email == normalized,
                EmailAddress.user_id == user_id,
            )
        )
        return self.db.execute(stmt).scalar_one_or_none()

    def find_by_contact(
        self, contact_id: uuid.UUID, user_id: uuid.UUID
    ) -> List[EmailAddress]:
        """Find all emails for a contact."""
        stmt = (
            select(EmailAddress)
            .where(
                and_(
                    EmailAddress.contact_id == contact_id,
                    EmailAddress.user_id == user_id,
                )
            )
            .options(joinedload(EmailAddress.sources))
            .order_by(EmailAddress.is_primary.desc(), EmailAddress.confidence_score.desc())
        )
        return list(self.db.execute(stmt).scalars().unique().all())

    def find_by_company(
        self, company_id: uuid.UUID, user_id: uuid.UUID
    ) -> List[EmailAddress]:
        """Find all emails for a company."""
        stmt = (
            select(EmailAddress)
            .where(
                and_(
                    EmailAddress.company_id == company_id,
                    EmailAddress.user_id == user_id,
                )
            )
            .options(joinedload(EmailAddress.sources))
            .order_by(EmailAddress.confidence_score.desc())
        )
        return list(self.db.execute(stmt).scalars().unique().all())

    def list_emails(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        verification_status: Optional[str] = None,
        email_type: Optional[str] = None,
        contact_id: Optional[uuid.UUID] = None,
        company_id: Optional[uuid.UUID] = None,
        min_confidence: Optional[float] = None,
    ) -> Tuple[List[EmailAddress], int]:
        """
        List emails with filtering and pagination.

        Returns:
            Tuple of (emails, total_count)
        """
        # Build base query
        stmt = select(EmailAddress).where(EmailAddress.user_id == user_id)

        # Apply filters
        if search:
            search_pattern = f"%{search.lower()}%"
            stmt = stmt.where(EmailAddress.normalized_email.ilike(search_pattern))

        if verification_status:
            stmt = stmt.where(EmailAddress.verification_status == verification_status)

        if email_type:
            stmt = stmt.where(EmailAddress.email_type == email_type)

        if contact_id:
            stmt = stmt.where(EmailAddress.contact_id == contact_id)

        if company_id:
            stmt = stmt.where(EmailAddress.company_id == company_id)

        if min_confidence is not None:
            stmt = stmt.where(EmailAddress.confidence_score >= min_confidence)

        # Get total count
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.db.execute(count_stmt).scalar_one()

        # Apply pagination and ordering
        stmt = (
            stmt.options(joinedload(EmailAddress.sources))
            .order_by(EmailAddress.confidence_score.desc(), EmailAddress.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        emails = list(self.db.execute(stmt).scalars().unique().all())

        return emails, total

    def update(self, email_address: EmailAddress, **kwargs) -> EmailAddress:
        """Update email address."""
        for key, value in kwargs.items():
            if hasattr(email_address, key):
                setattr(email_address, key, value)

        self.db.commit()
        self.db.refresh(email_address)
        return email_address

    def delete(self, email_address: EmailAddress) -> None:
        """Delete email address."""
        self.db.delete(email_address)
        self.db.commit()


class EmailSourceRepository:
    """Repository for email source operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        email_address_id: uuid.UUID,
        source_type: str,
        source_url: str,
        source_title: Optional[str] = None,
        evidence_text: Optional[str] = None,
        confidence_score: float = 0.5,
    ) -> EmailSource:
        """Create a new email source."""
        source = EmailSource(
            email_address_id=email_address_id,
            source_type=source_type,
            source_url=source_url,
            source_title=source_title,
            evidence_text=evidence_text,
            confidence_score=confidence_score,
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def get_by_email(self, email_address_id: uuid.UUID) -> List[EmailSource]:
        """Get all sources for an email address."""
        stmt = (
            select(EmailSource)
            .where(EmailSource.email_address_id == email_address_id)
            .order_by(EmailSource.confidence_score.desc(), EmailSource.retrieved_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())
