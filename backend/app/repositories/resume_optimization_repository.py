"""Persistence operations for resume optimizations."""

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models.resume_optimization import ResumeOptimization


class ResumeOptimizationRepository:
    """Repository for optimization result storage and retrieval."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(
        self, optimization_id: uuid.UUID, user_id: uuid.UUID
    ) -> ResumeOptimization | None:
        return (
            self.db.query(ResumeOptimization)
            .filter(
                ResumeOptimization.id == optimization_id,
                ResumeOptimization.user_id == user_id,
            )
            .first()
        )

    def get_cached(
        self,
        resume_id: uuid.UUID,
        job_match_id: uuid.UUID,
        user_id: uuid.UUID,
        source_hash: str,
    ) -> ResumeOptimization | None:
        return (
            self.db.query(ResumeOptimization)
            .filter(
                ResumeOptimization.resume_id == resume_id,
                ResumeOptimization.job_match_id == job_match_id,
                ResumeOptimization.user_id == user_id,
                ResumeOptimization.source_hash == source_hash,
            )
            .first()
        )

    def create(
        self,
        resume_id: uuid.UUID,
        job_match_id: uuid.UUID,
        user_id: uuid.UUID,
        source_hash: str,
        suggestions: list[dict[str, Any]],
        missing_keywords: list[dict[str, Any]],
    ) -> ResumeOptimization:
        optimization = ResumeOptimization(
            resume_id=resume_id,
            job_match_id=job_match_id,
            user_id=user_id,
            source_hash=source_hash,
            suggestions=suggestions,
            missing_keywords=missing_keywords,
        )
        self.db.add(optimization)
        self.db.commit()
        self.db.refresh(optimization)
        return optimization

    def update_suggestions(
        self, optimization: ResumeOptimization, suggestions: list[dict[str, Any]]
    ) -> ResumeOptimization:
        optimization.suggestions = suggestions
        self.db.add(optimization)
        self.db.commit()
        self.db.refresh(optimization)
        return optimization
