"""Resume service for business logic."""

import uuid
from typing import BinaryIO

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.repositories.resume_repository import ResumeRepository
from app.storage.local_storage import get_storage
from app.utils.file_validation import FileValidationError, sanitize_filename, validate_resume_file
from app.utils.text_extraction import TextExtractionError, extract_text_from_resume

logger = get_logger(__name__)


class ResumeService:
    """Service for resume operations."""

    def __init__(self, db: Session):
        self.db = db
        self.resume_repo = ResumeRepository(db)
        self.storage = get_storage()

    async def upload_resume(
        self, user_id: uuid.UUID, file: UploadFile
    ) -> tuple[uuid.UUID, str, str]:
        """
        Upload and parse a resume file.

        Args:
            user_id: User ID
            file: Uploaded file

        Returns:
            Tuple of (resume_id, parsing_status, parsing_error)

        Raises:
            HTTPException: If file validation fails
        """
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Filename is required",
            )

        # Read file content
        try:
            content = await file.read()
        except Exception as e:
            logger.error(f"Failed to read uploaded file: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to read file content",
            )

        # Validate file
        try:
            file_type, extension = validate_resume_file(file.filename, content)
        except FileValidationError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e),
            )

        # Generate storage key
        resume_id = uuid.uuid4()
        sanitized_filename = sanitize_filename(file.filename)

        # Save file to storage
        try:
            storage_key = await self.storage.save_file(
                file_id=str(resume_id),
                content=content,
                user_id=str(user_id),
            )
        except Exception as e:
            logger.error(f"Failed to save resume file: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save resume file",
            )

        # Extract text
        extracted_text, parsing_status = extract_text_from_resume(content, file_type)

        parsing_error = None
        if parsing_status == "failed":
            parsing_error = extracted_text
            extracted_text = None

        # Create resume record
        resume = self.resume_repo.create(
            user_id=user_id,
            original_filename=sanitized_filename,
            storage_key=storage_key,
            file_size=len(content),
            file_type=file_type,
            extracted_text=extracted_text,
            parsing_status=parsing_status,
            parsing_error=parsing_error,
        )

        logger.info(
            f"Resume uploaded successfully: {resume.id} (user: {user_id}, status: {parsing_status})"
        )

        return resume.id, parsing_status, parsing_error

    def get_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID):
        """
        Get resume by ID.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Returns:
            Resume instance

        Raises:
            HTTPException: If resume not found
        """
        resume = self.resume_repo.get_by_id(resume_id, user_id)
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found",
            )
        return resume

    def list_resumes(self, user_id: uuid.UUID, skip: int = 0, limit: int = 100):
        """
        List all resumes for a user.

        Args:
            user_id: User ID
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            Tuple of (resumes, total_count)
        """
        return self.resume_repo.get_by_user(user_id, skip, limit)

    def get_active_resume(self, user_id: uuid.UUID):
        """
        Get the active resume for a user.

        Args:
            user_id: User ID

        Returns:
            Active resume or None
        """
        return self.resume_repo.get_active_resume(user_id)

    def activate_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID):
        """
        Set a resume as active.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Returns:
            Updated resume

        Raises:
            HTTPException: If resume not found
        """
        resume = self.get_resume(resume_id, user_id)

        if resume.parsing_status != "success":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot activate resume with parsing errors",
            )

        resume = self.resume_repo.set_active(resume, user_id)
        logger.info(f"Resume activated: {resume_id} (user: {user_id})")
        return resume

    async def delete_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> None:
        """
        Delete a resume and its associated file.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Raises:
            HTTPException: If resume not found
        """
        resume = self.get_resume(resume_id, user_id)

        # Delete file from storage
        try:
            await self.storage.delete_file(resume.storage_key)
        except Exception as e:
            logger.error(f"Failed to delete resume file from storage: {e}")
            # Continue with database deletion even if file deletion fails

        # Delete resume record (cascade will delete analysis)
        self.resume_repo.delete(resume)
        logger.info(f"Resume deleted: {resume_id} (user: {user_id})")

    async def download_resume(self, resume_id: uuid.UUID, user_id: uuid.UUID) -> tuple[bytes, str, str]:
        """
        Download a resume file.

        Args:
            resume_id: Resume ID
            user_id: User ID

        Returns:
            Tuple of (file_content, filename, media_type)

        Raises:
            HTTPException: If resume not found or file cannot be retrieved
        """
        resume = self.get_resume(resume_id, user_id)

        # Retrieve file from storage
        try:
            file_content = await self.storage.get_file(resume.storage_key)
        except FileNotFoundError:
            logger.error(f"Resume file not found in storage: {resume.storage_key}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume file not found",
            )
        except Exception as e:
            logger.error(f"Failed to retrieve resume file from storage: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to retrieve resume file",
            )

        # Determine media type
        media_type_map = {
            "pdf": "application/pdf",
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "txt": "text/plain",
        }
        media_type = media_type_map.get(resume.file_type, "application/octet-stream")

        logger.info(f"Resume downloaded: {resume_id} (user: {user_id})")
        return file_content, resume.original_filename, media_type

