"""Company endpoints."""

import math
import uuid
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_active_user
from app.core.logging import get_logger
from app.db.session import get_db
from app.models.user import User
from app.schemas.company import (
    CompanyCreate,
    CompanyDetailResponse,
    CompanyListResponse,
    CompanyResponse,
    CompanyUpdate,
)
from app.schemas.contact import CompanyContactListOut, CompanyContactOut
from app.services.discovery_service import CompanyService
from app.services.contact_service import ContactManagementService

logger = get_logger(__name__)
router = APIRouter()


@router.get("", response_model=CompanyListResponse)
def list_companies(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    search: Optional[str] = Query(default=None),
    country: Optional[str] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
):
    """
    List companies for the current user.

    Args:
        current_user: Current authenticated user
        db: Database session
        page: Page number
        page_size: Items per page
        search: Search term
        country: Filter by country
        is_active: Filter by active status

    Returns:
        Paginated list of companies
    """
    try:
        company_service = CompanyService(db)

        companies, total = company_service.list_companies(
            user_id=current_user.id,
            page=page,
            page_size=page_size,
            search=search,
            country=country,
            is_active=is_active,
        )

        total_pages = math.ceil(total / page_size) if total > 0 else 1

        return CompanyListResponse(
            items=[CompanyResponse.model_validate(company) for company in companies],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    except Exception as e:
        logger.error(f"List companies error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list companies",
        )


@router.get("/{company_id}", response_model=CompanyDetailResponse)
def get_company(
    company_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Get a specific company with sources.

    Args:
        company_id: Company ID
        current_user: Current authenticated user
        db: Database session

    Returns:
        Company details with sources
    """
    try:
        import uuid as uuid_module

        company_uuid = uuid_module.UUID(company_id)
        company_service = CompanyService(db)
        company = company_service.get_company(company_uuid, current_user.id)

        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found",
            )

        return CompanyDetailResponse.model_validate(company)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid company ID format",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get company error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get company",
        )


@router.post("", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
def create_company(
    company_data: CompanyCreate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Create a new company manually.

    Args:
        company_data: Company creation data
        current_user: Current authenticated user
        db: Database session

    Returns:
        Created company
    """
    try:
        company_service = CompanyService(db)

        company = company_service.create_company(
            user_id=current_user.id, **company_data.model_dump()
        )

        logger.info(f"Company created manually: {company.name} by {current_user.email}")
        return CompanyResponse.model_validate(company)

    except Exception as e:
        logger.error(f"Create company error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create company",
        )


@router.patch("/{company_id}", response_model=CompanyResponse)
def update_company(
    company_id: str,
    company_data: CompanyUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Update a company.

    Args:
        company_id: Company ID
        company_data: Company update data
        current_user: Current authenticated user
        db: Database session

    Returns:
        Updated company
    """
    try:
        import uuid as uuid_module

        company_uuid = uuid_module.UUID(company_id)
        company_service = CompanyService(db)

        # Get existing company
        company = company_service.get_company(company_uuid, current_user.id)
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found",
            )

        # Update company
        updated_data = company_data.model_dump(exclude_unset=True)
        updated_company = company_service.update_company(company, **updated_data)

        logger.info(f"Company updated: {updated_company.name} by {current_user.email}")
        return CompanyResponse.model_validate(updated_company)

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid company ID format",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Update company error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update company",
        )


@router.delete("/{company_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_company(
    company_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
):
    """
    Delete a company.

    Args:
        company_id: Company ID
        current_user: Current authenticated user
        db: Database session
    """
    try:
        import uuid as uuid_module

        company_uuid = uuid_module.UUID(company_id)
        company_service = CompanyService(db)

        # Get existing company
        company = company_service.get_company(company_uuid, current_user.id)
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found",
            )

        # Delete company
        company_service.delete_company(company)

        logger.info(f"Company deleted: {company.name} by {current_user.email}")
        return None

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid company ID format",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Delete company error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete company",
        )


@router.get("/{company_id}/contacts", response_model=CompanyContactListOut)
def list_company_contacts(
    company_id: str,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[Session, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    min_relevance: Optional[float] = Query(None, ge=0.0, le=1.0),
    verification_status: Optional[str] = Query(None),
):
    """
    List contacts for a specific company.

    Args:
        company_id: Company ID
        current_user: Current authenticated user
        db: Database session
        page: Page number
        page_size: Items per page
        min_relevance: Minimum relevance score filter
        verification_status: Filter by verification status

    Returns:
        Paginated list of company contacts
    """
    try:
        company_uuid = uuid.UUID(company_id)
        
        # Verify company exists and belongs to user
        company_service = CompanyService(db)
        company = company_service.get_company(company_uuid, current_user.id)
        
        if not company:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Company not found",
            )
        
        # Get contacts
        contact_service = ContactManagementService(db)
        contacts, total = contact_service.list_company_contacts(
            company_id=company_uuid,
            user_id=current_user.id,
            page=page,
            page_size=page_size,
            min_relevance=min_relevance,
            verification_status=verification_status,
        )
        
        return CompanyContactListOut(
            contacts=[CompanyContactOut.model_validate(c) for c in contacts],
            total=total,
            page=page,
            page_size=page_size,
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid company ID format",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"List company contacts error: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list company contacts",
        )
