"""Job match repository for database operations."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.job_match import JobMatch


class JobMatchRepository:
    """Repository for job match database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, match_id: uuid.UUID, user_id: uuid.UUID) -> JobMatch | None:
        """Get job match by ID and user ID."""
        return (
            self.db.query(JobMatch)
            .filter(JobMatch.id == match_id, JobMatch.user_id == user_id)
            .first()
        )

    def get_by_resume_id(
        self, resume_id: uuid.UUID, user_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> tuple[list[JobMatch], int]:
        """Get all job matches for a resume."""
        query = self.db.query(JobMatch).filter(
            JobMatch.resume_id == resume_id, JobMatch.user_id == user_id
        )

        total = query.count()
        matches = query.order_by(JobMatch.created_at.desc()).offset(skip).limit(limit).all()

        return matches, total

    def get_by_user_id(
        self, user_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> tuple[list[JobMatch], int]:
        """Get all job matches for a user."""
        query = self.db.query(JobMatch).filter(JobMatch.user_id == user_id)

        total = query.count()
        matches = query.order_by(JobMatch.created_at.desc()).offset(skip).limit(limit).all()

        return matches, total

    def create(
        self,
        resume_id: uuid.UUID,
        user_id: uuid.UUID,
        job_title: str,
        job_description: str,
        company_name: str | None = None,
        **kwargs: Any,
    ) -> JobMatch:
        """Create a new job match."""
        match = JobMatch(
            resume_id=resume_id,
            user_id=user_id,
            job_title=job_title,
            company_name=company_name,
            job_description=job_description,
            **kwargs,
        )
        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match

    def update(self, match: JobMatch, **kwargs: Any) -> JobMatch:
        """Update job match fields."""
        for key, value in kwargs.items():
            if hasattr(match, key):
                setattr(match, key, value)

        self.db.add(match)
        self.db.commit()
        self.db.refresh(match)
        return match

    def delete(self, match: JobMatch) -> None:
        """Delete a job match."""
        self.db.delete(match)
        self.db.commit()
