"""Contact management API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.contact import (
    CompanyContactListOut,
    CompanyContactOut,
    CompanyContactUpdate,
    ContactListFilters,
    ContactListOut,
    ContactOut,
    ContactResearchRequest,
    ContactResearchRunListOut,
    ContactResearchRunOut,
    ContactUpdate,
)
from app.services.contact_service import ContactManagementService, ContactResearchService

logger = get_logger(__name__)
router = APIRouter()


@router.post("/research/{company_id}", response_model=ContactResearchRunOut, status_code=status.HTTP_202_ACCEPTED)
async def research_company_contacts(
    company_id: uuid.UUID,
    request: ContactResearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Initiate contact research for a company.

    This endpoint starts an asynchronous research process to discover
    decision-makers and key personnel at the specified company.
    """
    try:
        service = ContactResearchService(db)
        run_id = await service.research_contacts_for_company(
            current_user.id, company_id, request
        )

        # Fetch the created run
        run = service.run_repo.get_by_id(run_id, current_user.id)
        if not run:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Research run not found",
            )

        return ContactResearchRunOut.model_validate(run)

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Contact research failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Contact research failed",
        )


@router.get("", response_model=ContactListOut)
def list_contacts(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    title: Optional[str] = Query(None),
    verification_status: Optional[str] = Query(None),
    min_relevance: Optional[float] = Query(None, ge=0.0, le=1.0),
    company_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all contacts with filtering and pagination.

    Supports filtering by:
    - search: Search in name and title
    - title: Filter by job title
    - verification_status: Filter by verification status
    - min_relevance: Minimum relevance score
    - company_id: Filter by company
    """
    service = ContactManagementService(db)

    contacts, total = service.list_contacts(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        title=title,
        verification_status=verification_status,
        min_relevance=min_relevance,
        company_id=company_id,
    )

    return ContactListOut(
        contacts=[CompanyContactOut.model_validate(c) for c in contacts],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{contact_id}", response_model=ContactOut)
def get_contact(
    contact_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific contact by ID."""
    service = ContactManagementService(db)
    contact = service.get_contact(contact_id)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    return ContactOut.model_validate(contact)


@router.patch("/{contact_id}", response_model=ContactOut)
def update_contact(
    contact_id: uuid.UUID,
    update_data: ContactUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update contact information.

    Allows manual correction of contact details.
    """
    service = ContactManagementService(db)

    # Only update fields that were provided
    update_dict = update_data.model_dump(exclude_unset=True)

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    contact = service.update_contact(contact_id, current_user.id, **update_dict)

    if not contact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    return ContactOut.model_validate(contact)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a contact.

    Note: This deletes the contact and all associated company relationships.
    """
    service = ContactManagementService(db)

    # For now, we'll delete via company_contact relationships
    # In production, add proper authorization checks
    success = service.delete_company_contact(contact_id, current_user.id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contact not found",
        )

    return None
