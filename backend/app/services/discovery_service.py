"""Discovery service for company discovery operations."""

import uuid
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.integrations.discovery.base import DiscoveredCompany, DiscoverySearchParams
from app.integrations.discovery.provider_factory import ProviderFactory
from app.models.company import Company
from app.repositories.company_repository import (
    CompanyRepository,
    CompanySourceRepository,
    DiscoveryRunRepository,
    DiscoveryRunItemRepository,
)
from app.schemas.company import DiscoverySearchRequest
from app.utils.normalization import normalize_company_name, normalize_domain

logger = get_logger(__name__)


class DiscoveryService:
    """Service for discovery operations."""

    def __init__(self, db: Session):
        self.db = db
        self.company_repo = CompanyRepository(db)
        self.source_repo = CompanySourceRepository(db)
        self.run_repo = DiscoveryRunRepository(db)
        self.item_repo = DiscoveryRunItemRepository(db)

    async def execute_discovery(
        self, user_id: uuid.UUID, search_request: DiscoverySearchRequest
    ) -> uuid.UUID:
        """
        Execute a discovery search and save results.

        Args:
            user_id: User ID
            search_request: Discovery search parameters

        Returns:
            Discovery run ID
        """
        # Create discovery run
        run = self.run_repo.create(
            user_id=user_id,
            provider=search_request.provider,
            search_parameters=search_request.model_dump(),
            status="running",
        )

        try:
            # Create provider
            provider = ProviderFactory.create_provider(search_request.provider)

            # Execute discovery
            params = DiscoverySearchParams(
                technologies=search_request.technologies,
                locations=search_request.locations,
                keywords=search_request.keywords,
                limit=search_request.limit,
            )

            discovered_companies = await provider.discover(params)
            logger.info(
                f"Discovered {len(discovered_companies)} companies via {search_request.provider}"
            )

            # Process and save companies
            saved_count = 0
            for discovered in discovered_companies:
                try:
                    company = await self._process_discovered_company(user_id, discovered)
                    if company:
                        # Create discovery run item
                        self.item_repo.create(
                            discovery_run_id=run.id, company_id=company.id, status="saved"
                        )
                        saved_count += 1
                    else:
                        # Company already exists or skipped
                        self.item_repo.create(discovery_run_id=run.id, status="skipped")
                except Exception as e:
                    logger.error(f"Error processing company {discovered.name}: {e}")
                    self.item_repo.create(
                        discovery_run_id=run.id,
                        status="error",
                        processing_error=str(e),
                    )

            # Update run status
            self.run_repo.update_status(
                run,
                status="completed",
                total_discovered=len(discovered_companies),
                total_saved=saved_count,
            )

            # Clean up provider
            if hasattr(provider, "close"):
                await provider.close()

            logger.info(
                f"Discovery run {run.id} completed: {saved_count}/{len(discovered_companies)} saved"
            )
            return run.id

        except Exception as e:
            logger.error(f"Discovery run {run.id} failed: {e}", exc_info=True)
            self.run_repo.update_status(run, status="failed", error_message=str(e))
            raise

    async def _process_discovered_company(
        self, user_id: uuid.UUID, discovered: DiscoveredCompany
    ) -> Optional[Company]:
        """
        Process a discovered company and save to database.

        Handles deduplication and source tracking.

        Args:
            user_id: User ID
            discovered: Discovered company data

        Returns:
            Company instance or None if skipped
        """
        # Normalize data
        normalized_name = normalize_company_name(discovered.name)
        normalized_domain = normalize_domain(discovered.website) if discovered.website else None

        # Check for duplicates
        existing_company = None

        # First, try to find by external ID
        if discovered.external_id:
            existing_company = self.company_repo.find_by_external_id(
                discovered.provider, discovered.external_id, user_id
            )

        # If not found, try by domain
        if not existing_company and normalized_domain:
            existing_company = self.company_repo.find_by_normalized_domain(
                normalized_domain, user_id
            )

        if existing_company:
            # Company already exists, just add new source if not already present
            existing_sources = self.source_repo.get_by_company_id(existing_company.id)
            source_exists = any(
                s.provider == discovered.provider and s.external_id == discovered.external_id
                for s in existing_sources
            )

            if not source_exists:
                self.source_repo.create(
                    company_id=existing_company.id,
                    provider=discovered.provider,
                    source_url=discovered.source_url,
                    external_id=discovered.external_id,
                    raw_metadata=discovered.raw_metadata,
                    confidence_score=discovered.confidence_score,
                )
                logger.info(f"Added new source to existing company: {existing_company.name}")

            return None  # Indicate company was skipped (already exists)

        # Create new company
        company = self.company_repo.create(
            user_id=user_id,
            name=discovered.name,
            normalized_name=normalized_name,
            normalized_domain=normalized_domain,
            website=discovered.website,
            description=discovered.description,
            industry=discovered.industry,
            company_size=discovered.company_size,
            headquarters=discovered.headquarters,
            country=discovered.country,
            careers_url=discovered.careers_url,
            technologies=discovered.technologies,
        )

        # Create company source
        self.source_repo.create(
            company_id=company.id,
            provider=discovered.provider,
            source_url=discovered.source_url,
            external_id=discovered.external_id,
            raw_metadata=discovered.raw_metadata,
            confidence_score=discovered.confidence_score,
        )

        logger.info(f"Created new company: {company.name}")
        return company


class CompanyService:
    """Service for company CRUD operations."""

    def __init__(self, db: Session):
        self.db = db
        self.company_repo = CompanyRepository(db)

    def get_company(self, company_id: uuid.UUID, user_id: uuid.UUID) -> Optional[Company]:
        """Get company by ID."""
        return self.company_repo.get_by_id_with_sources(company_id, user_id)

    def list_companies(
        self,
        user_id: uuid.UUID,
        page: int = 1,
        page_size: int = 50,
        search: Optional[str] = None,
        country: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Company], int]:
        """List companies with pagination and filters."""
        skip = (page - 1) * page_size
        return self.company_repo.list_companies(
            user_id=user_id,
            skip=skip,
            limit=page_size,
            search=search,
            country=country,
            is_active=is_active,
        )

    def create_company(
        self, user_id: uuid.UUID, name: str, **kwargs
    ) -> Company:
        """Create a new company manually."""
        normalized_name = normalize_company_name(name)
        normalized_domain = None

        if kwargs.get("website"):
            normalized_domain = normalize_domain(kwargs["website"])

        return self.company_repo.create(
            user_id=user_id,
            name=name,
            normalized_name=normalized_name,
            normalized_domain=normalized_domain,
            **kwargs,
        )

    def update_company(
        self, company: Company, **kwargs
    ) -> Company:
        """Update a company."""
        # Update normalized fields if name or website changed
        if "name" in kwargs:
            kwargs["normalized_name"] = normalize_company_name(kwargs["name"])
        if "website" in kwargs:
            kwargs["normalized_domain"] = normalize_domain(kwargs["website"])

        return self.company_repo.update(company, **kwargs)

    def delete_company(self, company: Company) -> None:
        """Delete a company."""
        self.company_repo.delete(company)
