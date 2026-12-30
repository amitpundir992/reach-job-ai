"""Authenticated endpoints for job-specific resume optimization."""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_active_user, get_db
from app.models.user import User
from app.schemas.resume_optimization import (
    ResumeOptimizationRequest,
    ResumeOptimizationResponse,
    SuggestionDecisionRequest,
)
from app.services.resume_optimization_service import ResumeOptimizationService

router = APIRouter()


@router.post(
    "",
    response_model=ResumeOptimizationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_resume_optimization(
    request: ResumeOptimizationRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeOptimizationResponse:
    """Generate or return cached suggestions for the selected resume and match."""
    service = ResumeOptimizationService(db)
    return await service.optimize(user_id=current_user.id, request=request)


@router.get("/{optimization_id}", response_model=ResumeOptimizationResponse)
async def get_resume_optimization(
    optimization_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeOptimizationResponse:
    """Get one optimization owned by the authenticated user."""
    return ResumeOptimizationService(db).get(optimization_id, current_user.id)


@router.patch(
    "/{optimization_id}/suggestions/{suggestion_id}",
    response_model=ResumeOptimizationResponse,
)
async def decide_resume_optimization_suggestion(
    optimization_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    request: SuggestionDecisionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeOptimizationResponse:
    """Persist the user's accept or reject decision for one suggestion."""
    return ResumeOptimizationService(db).set_decision(
        optimization_id=optimization_id,
        suggestion_id=str(suggestion_id),
        user_id=current_user.id,
        decision=request.decision,
    )
