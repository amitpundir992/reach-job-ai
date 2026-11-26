"""Contact research and management service."""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.integrations.contact import (
    ContactProviderFactory,
    ContactResearchParams,
    DiscoveredContact,
)
from app.models.company import Company
from app.models.contact import CompanyContact, Contact
from app.repositories.company_repository import CompanyRepository
from app.repositories.contact_repository import (
    CompanyContactRepository,
    ContactRepository,
    ContactResearchRunRepository,
    ContactSourceRepository,
)
from app.schemas.contact import ContactResearchRequest
from app.services.relevance_scoring import RelevanceScorer
from app.utils.normalization import normalize_person_name

logger = get_logger(__name__)


class ContactResearchService:
    """Service for contact research operations."""

    def __init__(self, db: Session):
        self.db = db
        self.contact_repo = ContactRepository(db)
        self.source_repo = ContactSourceRepository(db)
        self.company_contact_repo = CompanyContactRepository(db)
        self.run_repo = ContactResearchRunRepository(db)
        self.company_repo = CompanyRepository(db)

    async def research_contacts_for_company(
        self, user_id: uuid.UUID, company_id: uuid.UUID, request: ContactResearchRequest
    ) -> uuid.UUID:
        """
        Research contacts for a company.

        Args:
            user_id: User ID
            company_id: Company ID
            request: Research request parameters

        Returns:
            Research run ID
        """
        # Get company
        company = self.company_repo.get_by_id_with_sources(company_id, user_id)
        if not company:
            raise ValueError("Company not found")

        # Create research run
        run = self.run_repo.create(
            user_id=user_id,
            company_id=company_id,
            search_parameters=request.model_dump(),
            status="running",
        )

        try:
            # Research contacts
            discovered_contacts = await self._research_contacts(company, request)

            logger.info(
                f"Discovered {len(discovered_contacts)} contacts for {company.name}"
            )

            # Process and save contacts
            verified_count = 0
            for discovered in discovered_contacts:
                try:
                    success = await self._process_discovered_contact(
                        user_id, company_id, discovered
                    )
                    if success:
                        verified_count += 1
                except Exception as e:
                    logger.error(
                        f"Error processing contact {discovered.full_name}: {e}"
                    )
                    continue

            # Update run status
            self.run_repo.update_status(
                run,
                status="completed",
                total_discovered=len(discovered_contacts),
                total_verified=verified_count,
            )

            logger.info(
                f"Research run {run.id} completed: {verified_count}/{len(discovered_contacts)} verified"
            )
            return run.id

        except Exception as e:
            logger.error(f"Research run {run.id} failed: {e}", exc_info=True)
            self.run_repo.update_status(run, status="failed", error_message=str(e))
            raise

    async def _research_contacts(
        self, company: Company, request: ContactResearchRequest
    ) -> List[DiscoveredContact]:
        """
        Execute contact research using configured providers.

        Args:
            company: Company instance
            request: Research request

        Returns:
            List of discovered contacts
        """
        all_contacts = []

        # Use website provider
        try:
            provider = ContactProviderFactory.create_provider("website")

            params = ContactResearchParams(
                company_name=company.name,
                company_website=company.website,
                target_positions=request.target_positions,
                max_contacts=request.max_contacts,
            )

            contacts = await provider.research_contacts(params)
            all_contacts.extend(contacts)

            # Clean up provider
            if hasattr(provider, "close"):
                await provider.close()

        except Exception as e:
            logger.error(f"Website research failed: {e}")

        return all_contacts

    async def _process_discovered_contact(
        self, user_id: uuid.UUID, company_id: uuid.UUID, discovered: DiscoveredContact
    ) -> bool:
        """
        Process a discovered contact and save to database.

        Args:
            user_id: User ID
            company_id: Company ID
            discovered: Discovered contact data

        Returns:
            True if contact was saved successfully
        """
        # Normalize name
        normalized_name = normalize_person_name(discovered.full_name)

        # Find or create contact
        contact = self.contact_repo.find_by_normalized_name(normalized_name)

        if not contact:
            # Create new contact
            contact = self.contact_repo.create(
                full_name=discovered.full_name,
                normalized_name=normalized_name,
                current_title=discovered.current_title,
                professional_summary=discovered.professional_summary,
                linkedin_url=discovered.linkedin_url,
                professional_website=discovered.professional_website,
                location=discovered.location,
            )
            logger.info(f"Created new contact: {contact.full_name}")

        # Create contact source
        self.source_repo.create(
            contact_id=contact.id,
            source_type=discovered.source_type,
            source_url=discovered.source_url,
            source_title=discovered.source_title,
            evidence_text=discovered.evidence_text,
            confidence_score=discovered.confidence_score,
        )

        # Calculate relevance and confidence scores
        relevance_score, relevance_explanation, relevance_factors = (
            RelevanceScorer.calculate_relevance_score(
                discovered.current_title, discovered.department
            )
        )

        confidence_score, confidence_explanation, confidence_factors = (
            RelevanceScorer.calculate_confidence_score(
                discovered.source_type,
                has_evidence=bool(discovered.evidence_text),
                source_quality="official" if "official" in discovered.source_type else "unknown",
            )
        )

        # Determine verification status
        verification_status = RelevanceScorer.determine_verification_status(
            discovered.source_type, confidence_score
        )

        # Check if company-contact relationship already exists
        existing_relationship = self.company_contact_repo.find_existing(
            company_id, contact.id, user_id
        )

        if existing_relationship:
            # Update existing relationship
            self.company_contact_repo.update(
                existing_relationship,
                relationship_title=discovered.current_title,
                department=discovered.department,
                relevance_score=relevance_score,
                verification_status=verification_status,
            )
            logger.info(
                f"Updated existing company-contact relationship: {contact.full_name}"
            )
        else:
            # Create new company-contact relationship
            self.company_contact_repo.create(
                company_id=company_id,
                contact_id=contact.id,
                user_id=user_id,
                relationship_title=discovered.current_title,
                department=discovered.department,
                relevance_score=relevance_score,
                verification_status=verification_status,
            )
            logger.info(
                f"Created new company-contact relationship: {contact.full_name}"
            )

        return True


class ContactManagementService:
    """Service for contact CRUD operations."""

    def __init__(self, db: Session):
        self.db = db
        self.contact_repo = ContactRepository(db)
        self.company_contact_repo = CompanyContactRepository(db)

    def get_contact(self, contact_id: uuid.UUID) -> Optional[Contact]:
        """Get contact by ID."""
        return self.contact_repo.get_by_id_with_sources(contact_id)

    def list_contacts(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 50,
        **filters,
    ) -> Tuple[List[CompanyContact], int]:
        """List contacts with pagination and filters."""
        skip = (page - 1) * page_size
        return self.company_contact_repo.list_contacts(
            user_id=user_id, skip=skip, limit=page_size, **filters
        )

    def list_company_contacts(
        self,
        company_id: uuid.UUID,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 50,
        **filters,
    ) -> Tuple[List[CompanyContact], int]:
        """List contacts for a specific company."""
        skip = (page - 1) * page_size
        return self.company_contact_repo.list_by_company(
            company_id=company_id, user_id=user_id, skip=skip, limit=page_size, **filters
        )

    def update_contact(
        self, contact_id: uuid.UUID, user_id: uuid.UUID, **kwargs
    ) -> Optional[Contact]:
        """Update a contact."""
        contact = self.contact_repo.get_by_id(contact_id)
        if not contact:
            return None

        # Update normalized name if full_name changed
        if "full_name" in kwargs:
            kwargs["normalized_name"] = normalize_person_name(kwargs["full_name"])

        return self.contact_repo.update(contact, **kwargs)

    def update_company_contact(
        self, company_contact_id: uuid.UUID, user_id: uuid.UUID, **kwargs
    ) -> Optional[CompanyContact]:
        """Update a company-contact relationship."""
        company_contact = self.company_contact_repo.get_by_id(
            company_contact_id, user_id
        )
        if not company_contact:
            return None

        return self.company_contact_repo.update(company_contact, **kwargs)

    def delete_company_contact(
        self, company_contact_id: uuid.UUID, user_id: uuid.UUID
    ) -> bool:
        """Delete a company-contact relationship."""
        company_contact = self.company_contact_repo.get_by_id(
            company_contact_id, user_id
        )
        if not company_contact:
            return False

        self.company_contact_repo.delete(company_contact)
        return True
