"""Email discovery and management API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.email import (
    EmailAddressListOut,
    EmailAddressOut,
    EmailAddressUpdate,
    EmailDiscoveryRequest,
    EmailDiscoveryResponse,
    EmailVerificationResponse,
)
from app.services.email_service import EmailDiscoveryService, EmailManagementService

logger = get_logger(__name__)
router = APIRouter()


@router.post(
    "/research/company/{company_id}",
    response_model=EmailDiscoveryResponse,
    status_code=status.HTTP_200_OK,
)
async def discover_company_emails(
    company_id: uuid.UUID,
    request: EmailDiscoveryRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Discover email addresses for a company.

    This endpoint discovers publicly available business email addresses
    from the company's website and other permitted sources.
    """
    try:
        service = EmailDiscoveryService(db)
        emails = await service.discover_company_emails(
            user_id=current_user.id,
            company_id=company_id,
            max_emails=request.max_emails,
        )

        return EmailDiscoveryResponse(
            emails_discovered=len(emails),
            emails_saved=len(emails),
            emails=[EmailAddressOut.model_validate(e) for e in emails],
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Email discovery failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email discovery failed",
        )


@router.post(
    "/research/contact/{contact_id}",
    response_model=EmailDiscoveryResponse,
    status_code=status.HTTP_200_OK,
)
async def discover_contact_emails(
    contact_id: uuid.UUID,
    request: EmailDiscoveryRequest,
    company_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Discover email addresses for a specific contact.

    This endpoint discovers publicly available email addresses
    for a contact from the company website and other permitted sources.
    """
    try:
        service = EmailDiscoveryService(db)
        emails = await service.discover_contact_emails(
            user_id=current_user.id,
            contact_id=contact_id,
            company_id=company_id,
            max_emails=request.max_emails,
        )

        return EmailDiscoveryResponse(
            emails_discovered=len(emails),
            emails_saved=len(emails),
            emails=[EmailAddressOut.model_validate(e) for e in emails],
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except Exception as e:
        logger.error(f"Email discovery failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Email discovery failed",
        )


@router.get("", response_model=EmailAddressListOut)
def list_emails(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    verification_status: Optional[str] = Query(None),
    email_type: Optional[str] = Query(None),
    contact_id: Optional[uuid.UUID] = Query(None),
    company_id: Optional[uuid.UUID] = Query(None),
    min_confidence: Optional[float] = Query(None, ge=0.0, le=1.0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List all email addresses with filtering and pagination.

    Supports filtering by:
    - search: Search in email address
    - verification_status: Filter by verification status
    - email_type: Filter by email type (business, generic_business, personal, unknown)
    - contact_id: Filter by contact
    - company_id: Filter by company
    - min_confidence: Minimum confidence score
    """
    service = EmailManagementService(db)

    emails, total = service.list_emails(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
        verification_status=verification_status,
        email_type=email_type,
        contact_id=contact_id,
        company_id=company_id,
        min_confidence=min_confidence,
    )

    return EmailAddressListOut(
        emails=[EmailAddressOut.model_validate(e) for e in emails],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{email_id}", response_model=EmailAddressOut)
def get_email(
    email_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific email address by ID."""
    service = EmailManagementService(db)
    email = service.get_email(email_id, current_user.id)

    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email address not found",
        )

    return EmailAddressOut.model_validate(email)


@router.get("/contact/{contact_id}", response_model=EmailAddressListOut)
def get_contact_emails(
    contact_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all email addresses for a specific contact."""
    service = EmailManagementService(db)

    emails, total = service.list_emails(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        contact_id=contact_id,
    )

    return EmailAddressListOut(
        emails=[EmailAddressOut.model_validate(e) for e in emails],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/company/{company_id}", response_model=EmailAddressListOut)
def get_company_emails(
    company_id: uuid.UUID,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all email addresses for a specific company."""
    service = EmailManagementService(db)

    emails, total = service.list_emails(
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        company_id=company_id,
    )

    return EmailAddressListOut(
        emails=[EmailAddressOut.model_validate(e) for e in emails],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/{email_id}/verify", response_model=EmailAddressOut)
async def verify_email(
    email_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Re-verify an email address.

    This endpoint re-runs verification checks (syntax, domain, MX)
    and updates the email's verification status and confidence score.
    """
    service = EmailManagementService(db)
    email = await service.verify_email(email_id, current_user.id)

    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email address not found",
        )

    return EmailAddressOut.model_validate(email)


@router.patch("/{email_id}", response_model=EmailAddressOut)
def update_email(
    email_id: uuid.UUID,
    update_data: EmailAddressUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update email address information.

    Allows manual correction of email details.
    """
    service = EmailManagementService(db)

    # Only update fields that were provided
    update_dict = update_data.model_dump(exclude_unset=True)

    if not update_dict:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No update data provided",
        )

    email = service.update_email(email_id, current_user.id, **update_dict)

    if not email:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email address not found",
        )

    return EmailAddressOut.model_validate(email)


@router.delete("/{email_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_email(
    email_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete an email address.

    Note: This deletes the email and all associated sources.
    """
    service = EmailManagementService(db)

    success = service.delete_email(email_id, current_user.id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Email address not found",
        )

    return None
