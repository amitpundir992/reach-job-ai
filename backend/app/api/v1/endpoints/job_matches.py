"""Job matching API endpoints."""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_active_user, get_db
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.job_match import JobMatchListResponse, JobMatchRequest, JobMatchResponse
from app.services.job_matching_service import JobMatchingService

logger = get_logger(__name__)

router = APIRouter()


@router.post(
    "/resumes/{resume_id}/match",
    response_model=JobMatchResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_job_match(
    resume_id: uuid.UUID,
    job_data: JobMatchRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> JobMatchResponse:
    """
    Analyze how well a resume matches a job description.

    This endpoint:
    1. Extracts requirements from the job description using AI
    2. Compares candidate skills against job requirements
    3. Calculates deterministic match scores (0-100) for:
       - Required skills (50% weight)
       - Preferred skills (20% weight)
       - Experience relevance (20% weight)
       - Education match (10% weight)
    4. Provides AI-generated recommendations and gap analysis

    The resume must be analyzed first before job matching.
    """
    service = JobMatchingService(db)
    result = await service.create_job_match(
        resume_id=resume_id, user_id=current_user.id, job_data=job_data
    )
    return result


@router.get("/matches/{match_id}", response_model=JobMatchResponse)
async def get_job_match(
    match_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> JobMatchResponse:
    """
    Get a specific job match by ID.
    """
    service = JobMatchingService(db)
    result = service.get_job_match(match_id=match_id, user_id=current_user.id)
    return result


@router.get("/resumes/{resume_id}/matches", response_model=JobMatchListResponse)
async def list_resume_matches(
    resume_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> JobMatchListResponse:
    """
    List all job matches for a specific resume.
    """
    service = JobMatchingService(db)
    matches, total = service.list_matches_for_resume(
        resume_id=resume_id, user_id=current_user.id, skip=skip, limit=limit
    )
    return JobMatchListResponse(items=matches, total=total)


@router.get("/matches", response_model=JobMatchListResponse)
async def list_user_matches(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> JobMatchListResponse:
    """
    List all job matches for the authenticated user across all resumes.
    """
    service = JobMatchingService(db)
    matches, total = service.list_matches_for_user(user_id=current_user.id, skip=skip, limit=limit)
    return JobMatchListResponse(items=matches, total=total)


@router.delete("/matches/{match_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job_match(
    match_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> None:
    """
    Delete a job match.
    """
    service = JobMatchingService(db)
    service.delete_job_match(match_id=match_id, user_id=current_user.id)
