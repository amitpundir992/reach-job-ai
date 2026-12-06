"""Resume analysis service using AI."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.integrations.ai.base import AIProviderError, AITimeoutError
from app.integrations.ai.provider_factory import AIProviderFactory
from app.repositories.resume_analysis_repository import ResumeAnalysisRepository
from app.repositories.resume_repository import ResumeRepository

logger = get_logger(__name__)


RESUME_ANALYSIS_PROMPT = """You are an expert resume analyzer. Extract structured information from the following resume text.

IMPORTANT RULES:
1. Extract ONLY information that is explicitly present in the resume
2. DO NOT invent or assume any information
3. If information is missing, leave it as null or empty
4. Preserve the exact wording from the resume where appropriate
5. For years/durations, only extract if explicitly stated

Resume Text:
{resume_text}

Extract the following information:
1. Full name (if present)
2. Professional headline/title (if present)
3. Professional summary (if present)
4. Skills (categorized: languages, frameworks, databases, tools, cloud, other)
5. Experience (job title, company, duration if stated, key responsibilities)
6. Projects (name, description, technologies, outcomes if stated)
7. Education (degree, institution, year if stated)

Respond with valid JSON only."""


RESUME_ANALYSIS_SCHEMA = {
    "type": "object",
    "properties": {
        "full_name": {"type": ["string", "null"]},
        "professional_headline": {"type": ["string", "null"]},
        "professional_summary": {"type": ["string", "null"]},
        "skills": {
            "type": "object",
            "properties": {
                "languages": {"type": "array", "items": {"type": "string"}},
                "frameworks": {"type": "array", "items": {"type": "string"}},
                "databases": {"type": "array", "items": {"type": "string"}},
                "tools": {"type": "array", "items": {"type": "string"}},
                "cloud": {"type": "array", "items": {"type": "string"}},
                "other": {"type": "array", "items": {"type": "string"}},
            },
        },
        "experience": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "company": {"type": "string"},
                    "duration": {"type": ["string", "null"]},
                    "responsibilities": {"type": "array", "items": {"type": "string"}},
                },
            },
        },
        "projects": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "description": {"type": "string"},
                    "technologies": {"type": "array", "items": {"type": "string"}},
                    "outcomes": {"type": ["string", "null"]},
                },
            },
        },
        "education": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "degree": {"type": "string"},
                    "institution": {"type": "string"},
                    "year": {"type": ["string", "null"]},
                },
            },
        },
    },
}


class ResumeAnalysisService:
    """Service for resume analysis operations."""

    def __init__(self, db: Session):
        self.db = db
        self.resume_repo = ResumeRepository(db)
        self.analysis_repo = ResumeAnalysisRepository(db)
        self.ai_provider = AIProviderFactory.get_default_provider()

    async def analyze_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> Dict[str, Any]:
        """
        Analyze resume using AI and store results.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Returns:
            Analysis result

        Raises:
            HTTPException: If resume not found or analysis fails
        """
        # Get resume
        resume = self.resume_repo.get_by_id(resume_id, user_id)
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found",
            )

        if resume.parsing_status != "success":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot analyze resume with parsing errors",
            )

        if not resume.extracted_text:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resume has no extracted text",
            )

        # Check if analysis already exists
        existing_analysis = self.analysis_repo.get_by_resume_id(resume_id, user_id)
        if existing_analysis and existing_analysis.analysis_status == "completed":
            logger.info(f"Returning existing analysis for resume {resume_id}")
            return self._format_analysis_result(existing_analysis)

        # Create or update analysis record
        if existing_analysis:
            analysis = self.analysis_repo.update(
                existing_analysis,
                analysis_status="pending",
                analysis_error=None,
            )
        else:
            analysis = self.analysis_repo.create(
                resume_id=resume_id,
                user_id=user_id,
                analysis_status="pending",
            )

        # Perform AI analysis
        try:
            user_prompt = RESUME_ANALYSIS_PROMPT.format(resume_text=resume.extracted_text)

            result = await self.ai_provider.generate_structured(
                system_prompt="You are a professional resume analysis assistant.",
                user_prompt=user_prompt,
                response_schema=RESUME_ANALYSIS_SCHEMA,
                temperature=0.3,
                timeout=30,
            )

            content = result.content

            # Update analysis with results
            analysis = self.analysis_repo.update(
                analysis,
                full_name=content.get("full_name"),
                professional_headline=content.get("professional_headline"),
                professional_summary=content.get("professional_summary"),
                skills=content.get("skills"),
                experience=content.get("experience"),
                projects=content.get("projects"),
                education=content.get("education"),
                analysis_status="completed",
                analyzed_at=datetime.now(timezone.utc),
            )

            logger.info(f"Resume analysis completed for resume {resume_id}")
            return self._format_analysis_result(analysis)

        except AITimeoutError as e:
            error_msg = "AI analysis timed out. Please try again."
            logger.error(f"Resume analysis timeout: {e}")
            self.analysis_repo.update(
                analysis,
                analysis_status="failed",
                analysis_error=error_msg,
            )
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail=error_msg,
            )

        except AIProviderError as e:
            error_msg = f"AI analysis failed: {str(e)}"
            logger.error(f"Resume analysis error: {e}")
            self.analysis_repo.update(
                analysis,
                analysis_status="failed",
                analysis_error=error_msg,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to analyze resume. Please try again later.",
            )

        except Exception as e:
            error_msg = f"Unexpected error during analysis: {str(e)}"
            logger.error(f"Unexpected resume analysis error: {e}", exc_info=True)
            self.analysis_repo.update(
                analysis,
                analysis_status="failed",
                analysis_error=error_msg,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred during analysis.",
            )

    def get_analysis(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> Dict[str, Any] | None:
        """
        Get resume analysis.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Returns:
            Analysis result or None
        """
        analysis = self.analysis_repo.get_by_resume_id(resume_id, user_id)
        if not analysis:
            return None

        return self._format_analysis_result(analysis)

    def _format_analysis_result(self, analysis) -> Dict[str, Any]:
        """Format analysis for response."""
        return {
            "id": str(analysis.id),
            "resume_id": str(analysis.resume_id),
            "full_name": analysis.full_name,
            "professional_headline": analysis.professional_headline,
            "professional_summary": analysis.professional_summary,
            "skills": analysis.skills or {},
            "experience": analysis.experience or [],
            "projects": analysis.projects or [],
            "education": analysis.education or [],
            "analysis_status": analysis.analysis_status,
            "analysis_error": analysis.analysis_error,
            "analyzed_at": analysis.analyzed_at.isoformat() if analysis.analyzed_at else None,
            "created_at": analysis.created_at.isoformat(),
            "updated_at": analysis.updated_at.isoformat(),
        }
