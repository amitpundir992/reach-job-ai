"""Resume API endpoints."""

import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_active_user, get_db
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.resume import (
    ResumeActivateResponse,
    ResumeListResponse,
    ResumeResponse,
    ResumeUploadResponse,
)
from app.schemas.resume_analysis import ResumeAnalysisResponse, ResumeAnalysisUpdateRequest
from app.services.resume_analysis_service import ResumeAnalysisService
from app.services.resume_service import ResumeService

logger = get_logger(__name__)

router = APIRouter()


@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeUploadResponse:
    """
    Upload a resume file.

    Supported formats: PDF, DOCX, TXT
    Maximum file size: 10MB
    """
    service = ResumeService(db)
    resume_id, parsing_status, parsing_error = await service.upload_resume(
        user_id=current_user.id, file=file
    )

    message = "Resume uploaded and parsed successfully"
    if parsing_status == "failed":
        message = "Resume uploaded but parsing failed"

    return ResumeUploadResponse(
        id=resume_id,
        parsing_status=parsing_status,
        parsing_error=parsing_error,
        message=message,
    )


@router.get("", response_model=ResumeListResponse)
async def list_resumes(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeListResponse:
    """
    List all resumes for the authenticated user.
    """
    service = ResumeService(db)
    resumes, total = service.list_resumes(user_id=current_user.id, skip=skip, limit=limit)

    return ResumeListResponse(
        items=[ResumeResponse.model_validate(r) for r in resumes],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.get("/{resume_id}", response_model=ResumeResponse)
async def get_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    """
    Get a specific resume by ID.
    """
    service = ResumeService(db)
    resume = service.get_resume(resume_id=resume_id, user_id=current_user.id)
    return ResumeResponse.model_validate(resume)


@router.get("/{resume_id}/download")
async def download_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """
    Download the original resume file.
    """
    service = ResumeService(db)
    file_content, filename, media_type = await service.download_resume(
        resume_id=resume_id, user_id=current_user.id
    )
    
    return StreamingResponse(
        iter([file_content]),
        media_type=media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.post("/{resume_id}/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    resume_id: uuid.UUID,
    force_reanalyze: bool = Query(default=False, description="Force reanalysis even if completed analysis exists"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeAnalysisResponse:
    """
    Analyze a resume using AI to extract structured information.
    
    Returns existing analysis if available unless force_reanalyze is True.
    """
    service = ResumeAnalysisService(db)
    result = await service.analyze_resume(
        resume_id=resume_id, user_id=current_user.id, force_reanalyze=force_reanalyze
    )
    return result


@router.get("/{resume_id}/analysis", response_model=ResumeAnalysisResponse)
async def get_resume_analysis(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeAnalysisResponse:
    """
    Get the analysis for a resume.
    """
    service = ResumeAnalysisService(db)
    result = service.get_analysis(resume_id=resume_id, user_id=current_user.id)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume analysis not found",
        )
    
    return result


@router.patch("/{resume_id}/analysis", response_model=ResumeAnalysisResponse)
async def update_resume_analysis(
    resume_id: uuid.UUID,
    update_request: ResumeAnalysisUpdateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeAnalysisResponse:
    """
    Update resume analysis with manual corrections.
    
    Allows the user to edit any field extracted by the AI analysis.
    """
    service = ResumeAnalysisService(db)
    result = service.update_analysis(
        resume_id=resume_id,
        user_id=current_user.id,
        update_data=update_request.model_dump(exclude_unset=True),
    )
    return result


@router.patch("/{resume_id}/activate", response_model=ResumeActivateResponse)
async def activate_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ResumeActivateResponse:
    """
    Set a resume as active. Only one resume can be active at a time.
    """
    service = ResumeService(db)
    resume = service.activate_resume(resume_id=resume_id, user_id=current_user.id)

    return ResumeActivateResponse(
        id=resume.id,
        is_active=resume.is_active,
        message="Resume activated successfully",
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> None:
    """
    Delete a resume and its associated file.
    """
    service = ResumeService(db)
    await service.delete_resume(resume_id=resume_id, user_id=current_user.id)
