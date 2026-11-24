"""Company repository for database operations."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload

from app.models.company import Company, CompanySource, DiscoveryRun, DiscoveryRunItem


class CompanyRepository:
    """Repository for company database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, company_id: uuid.UUID, user_id: uuid.UUID) -> Company | None:
        """Get company by ID for specific user."""
        return (
            self.db.query(Company)
            .filter(Company.id == company_id, Company.user_id == user_id)
            .first()
        )

    def get_by_id_with_sources(
        self, company_id: uuid.UUID, user_id: uuid.UUID
    ) -> Company | None:
        """Get company with sources by ID for specific user."""
        return (
            self.db.query(Company)
            .options(joinedload(Company.sources))
            .filter(Company.id == company_id, Company.user_id == user_id)
            .first()
        )

    def find_by_normalized_domain(
        self, normalized_domain: str, user_id: uuid.UUID
    ) -> Company | None:
        """Find company by normalized domain for specific user."""
        if not normalized_domain:
            return None
        return (
            self.db.query(Company)
            .filter(
                Company.normalized_domain == normalized_domain, Company.user_id == user_id
            )
            .first()
        )

    def find_by_external_id(
        self, provider: str, external_id: str, user_id: uuid.UUID
    ) -> Company | None:
        """Find company by external provider ID for specific user."""
        return (
            self.db.query(Company)
            .join(CompanySource)
            .filter(
                CompanySource.provider == provider,
                CompanySource.external_id == external_id,
                Company.user_id == user_id,
            )
            .first()
        )

    def list_companies(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        search: Optional[str] = None,
        country: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[List[Company], int]:
        """List companies for user with pagination and filters."""
        query = self.db.query(Company).filter(Company.user_id == user_id)

        # Apply search filter
        if search:
            search_term = f"%{search}%"
            query = query.filter(
                or_(
                    Company.name.ilike(search_term),
                    Company.normalized_name.ilike(search_term),
                    Company.description.ilike(search_term),
                )
            )

        # Apply country filter
        if country:
            query = query.filter(Company.country == country)

        # Apply active filter
        if is_active is not None:
            query = query.filter(Company.is_active == is_active)

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        companies = (
            query.order_by(Company.created_at.desc()).offset(skip).limit(limit).all()
        )

        return companies, total

    def create(
        self,
        user_id: uuid.UUID,
        name: str,
        normalized_name: str,
        normalized_domain: Optional[str] = None,
        **kwargs,
    ) -> Company:
        """Create a new company."""
        company = Company(
            user_id=user_id,
            name=name,
            normalized_name=normalized_name,
            normalized_domain=normalized_domain,
            **kwargs,
        )
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def update(self, company: Company, **kwargs) -> Company:
        """Update company."""
        for key, value in kwargs.items():
            if hasattr(company, key) and value is not None:
                setattr(company, key, value)

        company.updated_at = datetime.now(timezone.utc)
        self.db.add(company)
        self.db.commit()
        self.db.refresh(company)
        return company

    def delete(self, company: Company) -> None:
        """Delete company."""
        self.db.delete(company)
        self.db.commit()


class CompanySourceRepository:
    """Repository for company source database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        company_id: uuid.UUID,
        provider: str,
        source_url: Optional[str] = None,
        external_id: Optional[str] = None,
        raw_metadata: Optional[Dict[str, Any]] = None,
        confidence_score: Optional[float] = None,
    ) -> CompanySource:
        """Create a new company source."""
        source = CompanySource(
            company_id=company_id,
            provider=provider,
            source_url=source_url,
            external_id=external_id,
            raw_metadata=raw_metadata,
            confidence_score=confidence_score,
        )
        self.db.add(source)
        self.db.commit()
        self.db.refresh(source)
        return source

    def get_by_company_id(self, company_id: uuid.UUID) -> List[CompanySource]:
        """Get all sources for a company."""
        return self.db.query(CompanySource).filter(CompanySource.company_id == company_id).all()


class DiscoveryRunRepository:
    """Repository for discovery run database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, run_id: uuid.UUID, user_id: uuid.UUID) -> DiscoveryRun | None:
        """Get discovery run by ID for specific user."""
        return (
            self.db.query(DiscoveryRun)
            .filter(DiscoveryRun.id == run_id, DiscoveryRun.user_id == user_id)
            .first()
        )

    def list_runs(
        self,
        user_id: uuid.UUID,
        skip: int = 0,
        limit: int = 50,
        provider: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[DiscoveryRun], int]:
        """List discovery runs for user with pagination and filters."""
        query = self.db.query(DiscoveryRun).filter(DiscoveryRun.user_id == user_id)

        # Apply provider filter
        if provider:
            query = query.filter(DiscoveryRun.provider == provider)

        # Apply status filter
        if status:
            query = query.filter(DiscoveryRun.status == status)

        # Get total count
        total = query.count()

        # Apply pagination and ordering
        runs = query.order_by(DiscoveryRun.started_at.desc()).offset(skip).limit(limit).all()

        return runs, total

    def create(
        self,
        user_id: uuid.UUID,
        provider: str,
        search_parameters: Dict[str, Any],
        status: str = "pending",
    ) -> DiscoveryRun:
        """Create a new discovery run."""
        run = DiscoveryRun(
            user_id=user_id,
            provider=provider,
            search_parameters=search_parameters,
            status=status,
        )
        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run

    def update_status(
        self,
        run: DiscoveryRun,
        status: str,
        error_message: Optional[str] = None,
        total_discovered: Optional[int] = None,
        total_saved: Optional[int] = None,
    ) -> DiscoveryRun:
        """Update discovery run status."""
        run.status = status
        if error_message is not None:
            run.error_message = error_message
        if total_discovered is not None:
            run.total_discovered = total_discovered
        if total_saved is not None:
            run.total_saved = total_saved
        if status in ["completed", "failed"]:
            run.completed_at = datetime.now(timezone.utc)

        self.db.add(run)
        self.db.commit()
        self.db.refresh(run)
        return run


class DiscoveryRunItemRepository:
    """Repository for discovery run item database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        discovery_run_id: uuid.UUID,
        status: str = "discovered",
        company_id: Optional[uuid.UUID] = None,
        processing_error: Optional[str] = None,
    ) -> DiscoveryRunItem:
        """Create a new discovery run item."""
        item = DiscoveryRunItem(
            discovery_run_id=discovery_run_id,
            company_id=company_id,
            status=status,
            processing_error=processing_error,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def get_by_run_id(self, run_id: uuid.UUID) -> List[DiscoveryRunItem]:
        """Get all items for a discovery run."""
        return (
            self.db.query(DiscoveryRunItem)
            .filter(DiscoveryRunItem.discovery_run_id == run_id)
            .all()
        )
