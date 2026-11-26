"""Contact research run management API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_db
from app.core.logging import get_logger
from app.models.user import User
from app.repositories.contact_repository import ContactResearchRunRepository
from app.schemas.contact import ContactResearchRunListOut, ContactResearchRunOut

logger = get_logger(__name__)
router = APIRouter()


@router.get("/runs", response_model=ContactResearchRunListOut)
def list_research_runs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    company_id: Optional[uuid.UUID] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List contact research runs with pagination.

    Optionally filter by company_id.
    """
    repo = ContactResearchRunRepository(db)
    skip = (page - 1) * page_size

    runs, total = repo.list_runs(
        user_id=current_user.id,
        skip=skip,
        limit=page_size,
        company_id=company_id,
    )

    return ContactResearchRunListOut(
        runs=[ContactResearchRunOut.model_validate(run) for run in runs],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/runs/{run_id}", response_model=ContactResearchRunOut)
def get_research_run(
    run_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a specific research run by ID."""
    repo = ContactResearchRunRepository(db)
    run = repo.get_by_id(run_id, current_user.id)

    if not run:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Research run not found",
        )

    return ContactResearchRunOut.model_validate(run)
