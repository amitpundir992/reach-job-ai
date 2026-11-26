"""Contact repository for database operations."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from sqlalchemy import and_, func, or_
from sqlalchemy.orm import Session, joinedload

from app.core.logging import get_logger
from app.models.contact import CompanyContact, Contact, ContactResearchRun, ContactSource

logger = get_logger(__name__)


class ContactRepository:
    """Repository for Contact database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        full_name: str,
        normalized_name: str,
        current_title: Optional[str] = None,
        professional_summary: Optional[str] = None,
        linkedin_url: Optional[str] = None,
        professional_website: Optional[str] = None,
        location: Optional[str] = None,
    ) -> Contact:
        """Create a new contact."""
        contact = Contact(
            full_name=full_name,
            normalized_name=normalized_name,
            current_title=current_title,
            professional_summary=professional_summary,
            linkedin_url=linkedin_url,
            professional_website=professional_website,
            location=location,
        )
        self.db.add(contact)
        self.db.commit()
        self.db.refresh(contact)
        return contact

    def get_by_id(self, contact_id: uuid.UUID) -> Optional[Contact]:
        """Get contact by ID."""
        return self.db.query(Contact).filter(Contact.id == contact_id).first()

    def get_by_id_with_sources(self, contact_id: uuid.UUID) -> Optional[Contact]:
        """Get contact by ID with sources."""
        return (
            self.db.query(Contact)
            .options(joinedload(Contact.sources))
            .filter(Contact.id == contact_id)
            .first()
        )

    def find_by_normalized_name(self, normalized_name: str) -> Optional[Contact]:
        """Find contact by normalized name (fuzzy matching)."""
        return (
            self.db.query(Contact).filter(Contact.normalized_name == normalized_name).first()
        )

    def find_similar_contacts(self, normalized_name: str, limit: int = 5) -> List[Contact]:
        """Find similar contacts by name."""
        return (
            self.db.query(Contact)
            .filter(Contact.normalized_name.like(f"%{normalized_name}%"))
            .limit(limit)
            .all()
        )

    def update(self, contact: Contact, **kwargs) -> Contact:
        """Update contact."""
        for key, value in kwargs.items():
            if hasattr(contact, key):
                setattr(contact, key, value)
        contact.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(contact)
        return contact

    def delete(self, contact: Contact) -> None:
        """Delete contact."""
        self.db.delete(contact)
        self.db.commit()


class ContactSourceRepository:
    """Repository for ContactSource database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        contact_id: uuid.UUID,
        source_type: str,
        source_url: str,
        source_title: Optional[str] = None,
        evidence_text: Optional[str] = None,
        confidence_score: float = 0.5,
    ) -> ContactSource:
        """Create a new contact source."""
        source = ContactSource(
            contact_id=contact_id,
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

    def get_by_contact_id(self, contact_id: uuid.UUID) -> List[ContactSource]:
        """Get all sources for a contact."""
        return self.db.query(ContactSource).filter(ContactSource.contact_id == contact_id).all()


class CompanyContactRepository:
    """Repository for CompanyContact database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        company_id: uuid.UUID,
        contact_id: uuid.UUID,
        user_id: uuid.UUID,
        relationship_title: str,
        department: Optional[str] = None,
        relevance_score: float = 0.5,
        verification_status: str = "unverified",
    ) -> CompanyContact:
        """Create a new company-contact relationship."""
        company_contact = CompanyContact(
            company_id=company_id,
            contact_id=contact_id,
            user_id=user_id,
            relationship_title=relationship_title,
            department=department,
            relevance_score=relevance_score,
            verification_status=verification_status,
        )
        self.db.add(company_contact)
        self.db.commit()
        self.db.refresh(company_contact)
        return company_contact

    def get_by_id(self, company_contact_id: uuid.UUID, user_id: uuid.UUID) -> Optional[CompanyContact]:
        """Get company-contact relationship by ID."""
        return (
            self.db.query(CompanyContact)
            .filter(and_(CompanyContact.id == company_contact_id, CompanyContact.user_id == user_id))
            .first()
        )

    def find_existing(
        self, company_id: uuid.UUID, contact_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[CompanyContact]:
        """Find existing company-contact relationship."""
        return (
            self.db.query(CompanyContact)
            .filter(
                and_(
                    CompanyContact.company_id == company_id,
                    CompanyContact.contact_id == contact_id,
                    CompanyContact.user_id == user_id,
                )
            )
            .first()
        )

    def list_by_company(
        self,
        company_id: uuid.UUID,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        min_relevance: Optional[float] = None,
        verification_status: Optional[str] = None,
    ) -> Tuple[List[CompanyContact], int]:
        """List contacts for a company."""
        query = self.db.query(CompanyContact).filter(
            and_(CompanyContact.company_id == company_id, CompanyContact.user_id == user_id)
        )

        if min_relevance is not None:
            query = query.filter(CompanyContact.relevance_score >= min_relevance)

        if verification_status:
            query = query.filter(CompanyContact.verification_status == verification_status)

        total = query.count()

        contacts = (
            query.options(joinedload(CompanyContact.contact).joinedload(Contact.sources))
            .order_by(CompanyContact.relevance_score.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return contacts, total

    def list_contacts(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        title: Optional[str] = None,
        verification_status: Optional[str] = None,
        min_relevance: Optional[float] = None,
        company_id: Optional[uuid.UUID] = None,
    ) -> Tuple[List[CompanyContact], int]:
        """List all contacts with filters."""
        query = (
            self.db.query(CompanyContact)
            .join(Contact)
            .filter(CompanyContact.user_id == user_id)
        )

        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Contact.full_name.ilike(search_term),
                    Contact.current_title.ilike(search_term),
                    CompanyContact.relationship_title.ilike(search_term),
                )
            )

        if title:
            title_term = f"%{title}%"
            query = query.filter(
                or_(
                    Contact.current_title.ilike(title_term),
                    CompanyContact.relationship_title.ilike(title_term),
                )
            )

        if verification_status:
            query = query.filter(CompanyContact.verification_status == verification_status)

        if min_relevance is not None:
            query = query.filter(CompanyContact.relevance_score >= min_relevance)

        if company_id:
            query = query.filter(CompanyContact.company_id == company_id)

        total = query.count()

        contacts = (
            query.options(joinedload(CompanyContact.contact).joinedload(Contact.sources))
            .order_by(CompanyContact.relevance_score.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return contacts, total

    def update(self, company_contact: CompanyContact, **kwargs) -> CompanyContact:
        """Update company-contact relationship."""
        for key, value in kwargs.items():
            if hasattr(company_contact, key) and value is not None:
                setattr(company_contact, key, value)
        company_contact.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(company_contact)
        return company_contact

    def delete(self, company_contact: CompanyContact) -> None:
        """Delete company-contact relationship."""
        self.db.delete(company_contact)
        self.db.commit()


class ContactResearchRunRepository:
    """Repository for ContactResearchRun database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: uuid.UUID,
        company_id: uuid.UUID,
        search_parameters: dict,
        status: str = "pending",
    ) -> ContactResearchRun:
        """Create a new research run."""
        run = ContactResearchRun(
            user_id=user_id,
            company_id=company_id,
            search_parameters=search_parameters,
            status=status,
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def get_by_id(self, run_id: uuid.UUID, user_id: uuid.UUID) -> Optional[ContactResearchRun]:
        """Get research run by ID."""
        return (
            self.db.query(ContactResearchRun)
            .filter(and_(ContactResearchRun.id == run_id, ContactResearchRun.user_id == user_id))
            .first()
        )

    def list_runs(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        company_id: Optional[uuid.UUID] = None,
    ) -> Tuple[List[ContactResearchRun], int]:
        """List research runs."""
        query = self.db.query(ContactResearchRun).filter(ContactResearchRun.user_id == user_id)

        if company_id:
            query = query.filter(ContactResearchRun.company_id == company_id)

        total = query.count()

        runs = (
            query.order_by(ContactResearchRun.started_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

        return runs, total

    def update_status(
        self,
        run: ContactResearchRun,
        status: str,
        total_discovered: Optional[int] = None,
        total_verified: Optional[int] = None,
        error_message: Optional[str] = None,
    ) -> ContactResearchRun:
        """Update research run status."""
        run.status = status

        if total_discovered is not None:
            run.total_discovered = total_discovered

        if total_verified is not None:
            run.total_verified = total_verified

        if error_message is not None:
            run.error_message = error_message

        if status in ["completed", "failed"]:
            run.completed_at = datetime.now(timezone.utc)

        self.db.commit()
        self.db.refresh(run)
        return run
