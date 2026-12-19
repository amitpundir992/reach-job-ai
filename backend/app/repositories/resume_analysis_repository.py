"""Resume analysis repository for database operations."""

import uuid
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.models.resume_analysis import ResumeAnalysis


class ResumeAnalysisRepository:
    """Repository for resume analysis database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_resume_id(
        self, resume_id: uuid.UUID, user_id: uuid.UUID
    ) -> ResumeAnalysis | None:
        """Get resume analysis by resume ID and user ID."""
        return (
            self.db.query(ResumeAnalysis)
            .filter(ResumeAnalysis.resume_id == resume_id, ResumeAnalysis.user_id == user_id)
            .first()
        )

    def create(
        self,
        resume_id: uuid.UUID,
        user_id: uuid.UUID,
        full_name: str | None = None,
        professional_headline: str | None = None,
        professional_summary: str | None = None,
        skills: Dict[str, Any] | None = None,
        experience: Dict[str, Any] | None = None,
        projects: Dict[str, Any] | None = None,
        education: Dict[str, Any] | None = None,
        analysis_status: str = "pending",
        analysis_error: str | None = None,
        analyzed_at: Any = None,
    ) -> ResumeAnalysis:
        """Create a new resume analysis."""
        analysis = ResumeAnalysis(
            resume_id=resume_id,
            user_id=user_id,
            full_name=full_name,
            professional_headline=professional_headline,
            professional_summary=professional_summary,
            skills=skills,
            experience=experience,
            projects=projects,
            education=education,
            analysis_status=analysis_status,
            analysis_error=analysis_error,
            analyzed_at=analyzed_at,
        )
        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis

    def update(self, analysis: ResumeAnalysis, **kwargs) -> ResumeAnalysis:
        """Update resume analysis fields."""
        for key, value in kwargs.items():
            if hasattr(analysis, key):
                setattr(analysis, key, value)

        self.db.add(analysis)
        self.db.commit()
        self.db.refresh(analysis)
        return analysis
