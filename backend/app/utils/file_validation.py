"""File validation utilities for secure file handling."""

import mimetypes
from typing import Tuple

from app.core.logging import get_logger

logger = get_logger(__name__)

# Maximum file size: 10MB
MAX_FILE_SIZE = 10 * 1024 * 1024

# Allowed file extensions and their MIME types
ALLOWED_EXTENSIONS = {
    ".pdf": ["application/pdf"],
    ".docx": [
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ],
    ".txt": ["text/plain"],
}

# Magic bytes for file type detection
MAGIC_BYTES = {
    "pdf": b"%PDF-",
    "docx": b"PK\x03\x04",  # ZIP format (DOCX is ZIP)
    "txt": None,  # No specific magic bytes for plain text
}


class FileValidationError(Exception):
    """Exception raised for file validation errors."""

    pass


def validate_file_extension(filename: str) -> str:
    """
    Validate file extension.

    Args:
        filename: Original filename

    Returns:
        File extension (e.g., '.pdf')

    Raises:
        FileValidationError: If extension is not allowed
    """
    # Get extension (lowercase)
    ext = None
    for allowed_ext in ALLOWED_EXTENSIONS.keys():
        if filename.lower().endswith(allowed_ext):
            ext = allowed_ext
            break

    if not ext:
        raise FileValidationError(
            f"File type not supported. Allowed types: {', '.join(ALLOWED_EXTENSIONS.keys())}"
        )

    return ext


def validate_file_size(content: bytes) -> None:
    """
    Validate file size.

    Args:
        content: File content as bytes

    Raises:
        FileValidationError: If file is too large or empty
    """
    file_size = len(content)

    if file_size == 0:
        raise FileValidationError("File is empty")

    if file_size > MAX_FILE_SIZE:
        max_mb = MAX_FILE_SIZE / (1024 * 1024)
        raise FileValidationError(
            f"File size exceeds maximum allowed size of {max_mb}MB"
        )


def validate_file_content(content: bytes, expected_type: str) -> None:
    """
    Validate file content using magic bytes.

    Args:
        content: File content as bytes
        expected_type: Expected file type ('pdf', 'docx', 'txt')

    Raises:
        FileValidationError: If content doesn't match expected type
    """
    if expected_type == "txt":
        # For text files, just check if it's valid UTF-8
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            raise FileValidationError(
                "Text file is not valid UTF-8 encoded"
            )
        return

    # Check magic bytes for PDF and DOCX
    magic = MAGIC_BYTES.get(expected_type)
    if magic and not content.startswith(magic):
        raise FileValidationError(
            f"File content does not match expected type: {expected_type}"
        )


def validate_resume_file(
    filename: str, content: bytes
) -> Tuple[str, str]:
    """
    Comprehensive resume file validation.

    Args:
        filename: Original filename
        content: File content as bytes

    Returns:
        Tuple of (file_type, file_extension)

    Raises:
        FileValidationError: If validation fails
    """
    # Validate extension
    extension = validate_file_extension(filename)

    # Validate size
    validate_file_size(content)

    # Determine file type
    file_type = extension.lstrip(".")

    # Validate content
    validate_file_content(content, file_type)

    logger.info(
        f"File validation successful: {filename} ({len(content)} bytes, type: {file_type})"
    )

    return file_type, extension


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename for safe storage.

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    # Remove directory components
    filename = filename.split("/")[-1].split("\\")[-1]

    # Remove potentially dangerous characters
    safe_chars = set(
        "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_ "
    )
    filename = "".join(c if c in safe_chars else "_" for c in filename)

    # Limit length
    if len(filename) > 255:
        # Preserve extension
        name_part = filename[:240]
        ext_part = filename[-15:]
        filename = name_part + ext_part

    return filename
