"""Email discovery and management service."""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.integrations.email import (
    DiscoveredEmail,
    EmailDiscoveryParams,
    EmailProviderFactory,
)
from app.models.company import Company
from app.models.contact import Contact
from app.models.email import EmailAddress
from app.repositories.company_repository import CompanyRepository
from app.repositories.contact_repository import ContactRepository
from app.repositories.email_repository import EmailRepository, EmailSourceRepository
from app.services.email_verification import EmailVerificationService
from app.utils.email_validation import normalize_email
from app.utils.normalization import normalize_domain

logger = get_logger(__name__)


class EmailDiscoveryService:
    """Service for email discovery operations."""

    def __init__(self, db: Session):
        self.db = db
        self.email_repo = EmailRepository(db)
        self.source_repo = EmailSourceRepository(db)
        self.company_repo = CompanyRepository(db)
        self.contact_repo = ContactRepository(db)
        self.verification_service = EmailVerificationService()

    async def discover_company_emails(
        self,
        user_id: uuid.UUID,
        company_id: uuid.UUID,
        max_emails: int = 10,
    ) -> List[EmailAddress]:
        """
        Discover and save email addresses for a company.

        Args:
            user_id: User ID
            company_id: Company ID
            max_emails: Maximum emails to discover

        Returns:
            List of discovered and saved email addresses
        """
        # Get company
        company = self.company_repo.get_by_id_with_sources(company_id, user_id)
        if not company:
            raise ValueError("Company not found")

        logger.info(f"Starting email discovery for company: {company.name}")

        # Prepare discovery parameters
        params = EmailDiscoveryParams(
            company_name=company.name,
            company_website=company.website,
            company_domain=company.normalized_domain,
            max_emails=max_emails,
        )

        # Discover emails using website provider
        discovered_emails = await self._discover_from_providers(params)

        logger.info(f"Discovered {len(discovered_emails)} emails for {company.name}")

        # Process and save discovered emails
        saved_emails = []
        for discovered in discovered_emails:
            try:
                email_address = await self._process_discovered_email(
                    user_id=user_id,
                    company_id=company_id,
                    contact_id=None,
                    discovered=discovered,
                )
                if email_address:
                    saved_emails.append(email_address)
            except Exception as e:
                logger.error(f"Error processing email {discovered.email}: {e}")
                continue

        logger.info(f"Saved {len(saved_emails)} emails for {company.name}")
        return saved_emails

    async def discover_contact_emails(
        self,
        user_id: uuid.UUID,
        contact_id: uuid.UUID,
        company_id: Optional[uuid.UUID] = None,
        max_emails: int = 5,
    ) -> List[EmailAddress]:
        """
        Discover email addresses for a specific contact.

        Args:
            user_id: User ID
            contact_id: Contact ID
            company_id: Optional company ID for context
            max_emails: Maximum emails to discover

        Returns:
            List of discovered and saved email addresses
        """
        # Get contact
        contact = self.contact_repo.get_by_id_with_sources(contact_id)
        if not contact:
            raise ValueError("Contact not found")

        logger.info(f"Starting email discovery for contact: {contact.full_name}")

        # Get company if provided
        company = None
        if company_id:
            company = self.company_repo.get_by_id(company_id, user_id)

        # Prepare discovery parameters
        params = EmailDiscoveryParams(
            company_name=company.name if company else "",
            company_website=company.website if company else None,
            company_domain=company.normalized_domain if company else None,
            contact_name=contact.full_name,
            max_emails=max_emails,
        )

        # Discover emails
        discovered_emails = await self._discover_from_providers(params)

        logger.info(f"Discovered {len(discovered_emails)} emails for {contact.full_name}")

        # Process and save discovered emails
        saved_emails = []
        for discovered in discovered_emails:
            try:
                email_address = await self._process_discovered_email(
                    user_id=user_id,
                    company_id=company_id,
                    contact_id=contact_id,
                    discovered=discovered,
                )
                if email_address:
                    saved_emails.append(email_address)
            except Exception as e:
                logger.error(f"Error processing email {discovered.email}: {e}")
                continue

        logger.info(f"Saved {len(saved_emails)} emails for {contact.full_name}")
        return saved_emails

    async def _discover_from_providers(
        self, params: EmailDiscoveryParams
    ) -> List[DiscoveredEmail]:
        """
        Discover emails using configured providers.

        Args:
            params: Discovery parameters

        Returns:
            List of discovered emails
        """
        all_emails = []

        # Use website provider
        try:
            provider = EmailProviderFactory.create_provider("website")
            emails = await provider.discover_emails(params)
            all_emails.extend(emails)
        except Exception as e:
            logger.error(f"Website provider failed: {e}")

        return all_emails

    async def _process_discovered_email(
        self,
        user_id: uuid.UUID,
        company_id: Optional[uuid.UUID],
        contact_id: Optional[uuid.UUID],
        discovered: DiscoveredEmail,
    ) -> Optional[EmailAddress]:
        """
        Process a discovered email: verify and save to database.

        Args:
            user_id: User ID
            company_id: Optional company ID
            contact_id: Optional contact ID
            discovered: Discovered email data

        Returns:
            EmailAddress instance if saved, None if skipped
        """
        # Verify email
        verification_result = self.verification_service.verify_email(
            discovered.email, discovered.source_type
        )

        # Skip if invalid
        if verification_result["verification_status"] == "invalid":
            logger.debug(f"Skipping invalid email: {discovered.email}")
            return None

        # Check if email already exists for this user
        existing_email = self.email_repo.find_by_email(discovered.email, user_id)

        if existing_email:
            # Update if verification improved
            if (
                verification_result["confidence_score"] > existing_email.confidence_score
                or verification_result["verification_status"] != existing_email.verification_status
            ):
                self.email_repo.update(
                    existing_email,
                    verification_status=verification_result["verification_status"],
                    confidence_score=verification_result["confidence_score"],
                    email_type=verification_result["email_type"],
                )

            # Add new source if URL is different
            existing_sources = self.source_repo.get_by_email(existing_email.id)
            source_urls = [s.source_url for s in existing_sources]

            if discovered.source_url not in source_urls:
                self.source_repo.create(
                    email_address_id=existing_email.id,
                    source_type=discovered.source_type,
                    source_url=discovered.source_url,
                    source_title=discovered.source_title,
                    evidence_text=discovered.evidence_text,
                    confidence_score=discovered.confidence_score,
                )

            return existing_email

        # Create new email address
        email_address = self.email_repo.create(
            email=discovered.email,
            normalized_email=verification_result["normalized_email"],
            user_id=user_id,
            contact_id=contact_id,
            company_id=company_id,
            email_type=verification_result["email_type"],
            verification_status=verification_result["verification_status"],
            confidence_score=verification_result["confidence_score"],
            is_primary=False,
        )

        # Create email source
        self.source_repo.create(
            email_address_id=email_address.id,
            source_type=discovered.source_type,
            source_url=discovered.source_url,
            source_title=discovered.source_title,
            evidence_text=discovered.evidence_text,
            confidence_score=discovered.confidence_score,
        )

        logger.info(f"Created email: {email_address.email}")
        return email_address


class EmailManagementService:
    """Service for email CRUD operations."""

    def __init__(self, db: Session):
        self.db = db
        self.email_repo = EmailRepository(db)
        self.verification_service = EmailVerificationService()

    def get_email(self, email_id: uuid.UUID, user_id: uuid.UUID) -> Optional[EmailAddress]:
        """Get email by ID."""
        return self.email_repo.get_by_id_with_relations(email_id, user_id)

    def list_emails(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 50,
        **filters,
    ) -> Tuple[List[EmailAddress], int]:
        """List emails with pagination and filters."""
        skip = (page - 1) * page_size
        return self.email_repo.list_emails(
            user_id=user_id, skip=skip, limit=page_size, **filters
        )

    def update_email(
        self, email_id: uuid.UUID, user_id: uuid.UUID, **kwargs
    ) -> Optional[EmailAddress]:
        """Update an email address."""
        email = self.email_repo.get_by_id(email_id, user_id)
        if not email:
            return None

        # Update normalized email if email changed
        if "email" in kwargs:
            kwargs["normalized_email"] = normalize_email(kwargs["email"])

        return self.email_repo.update(email, **kwargs)

    async def verify_email(
        self, email_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[EmailAddress]:
        """Re-verify an email address."""
        email = self.email_repo.get_by_id(email_id, user_id)
        if not email:
            return None

        # Get first source for context
        sources = self.source_repo.get_by_email(email.id)
        source_type = sources[0].source_type if sources else "unknown"

        # Verify
        verification_result = self.verification_service.verify_email(
            email.email, source_type
        )

        # Update email
        return self.email_repo.update(
            email,
            verification_status=verification_result["verification_status"],
            confidence_score=verification_result["confidence_score"],
            email_type=verification_result["email_type"],
        )

    def delete_email(self, email_id: uuid.UUID, user_id: uuid.UUID) -> bool:
        """Delete an email address."""
        email = self.email_repo.get_by_id(email_id, user_id)
        if not email:
            return False

        self.email_repo.delete(email)
        return True
