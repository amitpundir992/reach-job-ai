"""Resume repository for database operations."""

import uuid
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.resume import Resume


class ResumeRepository:
    """Repository for resume database operations."""

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> Resume | None:
        """Get resume by ID and user ID."""
        return (
            self.db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user_id)
            .first()
        )

    def get_by_user(
        self, user_id: uuid.UUID, skip: int = 0, limit: int = 100
    ) -> Tuple[List[Resume], int]:
        """Get all resumes for a user with pagination."""
        query = self.db.query(Resume).filter(Resume.user_id == user_id)
        total = query.count()
        items = query.order_by(Resume.created_at.desc()).offset(skip).limit(limit).all()
        return items, total

    def get_active_resume(self, user_id: uuid.UUID) -> Resume | None:
        """Get the active resume for a user."""
        return (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id, Resume.is_active == True)
            .first()
        )

    def create(
        self,
        user_id: uuid.UUID,
        original_filename: str,
        storage_key: str,
        file_size: int,
        file_type: str,
        extracted_text: str | None = None,
        parsing_status: str = "pending",
        parsing_error: str | None = None,
    ) -> Resume:
        """Create a new resume."""
        resume = Resume(
            user_id=user_id,
            original_filename=original_filename,
            storage_key=storage_key,
            file_size=file_size,
            file_type=file_type,
            extracted_text=extracted_text,
            parsing_status=parsing_status,
            parsing_error=parsing_error,
            is_active=False,
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def update(self, resume: Resume, **kwargs) -> Resume:
        """Update resume fields."""
        for key, value in kwargs.items():
            if hasattr(resume, key):
                setattr(resume, key, value)

        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def set_active(self, resume: Resume, user_id: uuid.UUID) -> Resume:
        """Set a resume as active and deactivate all other user resumes."""
        # Deactivate all user resumes
        self.db.query(Resume).filter(Resume.user_id == user_id).update(
            {"is_active": False}, synchronize_session=False
        )

        # Activate the specified resume
        resume.is_active = True
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def delete(self, resume: Resume) -> None:
        """Delete a resume."""
        self.db.delete(resume)
        self.db.commit()
