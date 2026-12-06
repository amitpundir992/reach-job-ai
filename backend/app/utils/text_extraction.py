"""Text extraction utilities for resume files."""

import io
from typing import Tuple

import pdfplumber
from docx import Document

from app.core.logging import get_logger

logger = get_logger(__name__)


class TextExtractionError(Exception):
    """Exception raised for text extraction errors."""

    pass


def extract_text_from_pdf(content: bytes) -> str:
    """
    Extract text from PDF file.

    Args:
        content: PDF file content as bytes

    Returns:
        Extracted text

    Raises:
        TextExtractionError: If extraction fails
    """
    try:
        text_parts = []

        with pdfplumber.open(io.BytesIO(content)) as pdf:
            for page_num, page in enumerate(pdf.pages, start=1):
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        if not text_parts:
            raise TextExtractionError(
                "No text could be extracted from PDF. The file may be scanned without OCR."
            )

        full_text = "\n\n".join(text_parts)
        logger.info(f"Extracted {len(full_text)} characters from PDF")

        return full_text.strip()

    except TextExtractionError:
        raise
    except Exception as e:
        logger.error(f"PDF text extraction failed: {e}", exc_info=True)
        raise TextExtractionError(f"Failed to extract text from PDF: {str(e)}")


def extract_text_from_docx(content: bytes) -> str:
    """
    Extract text from DOCX file.

    Args:
        content: DOCX file content as bytes

    Returns:
        Extracted text

    Raises:
        TextExtractionError: If extraction fails
    """
    try:
        doc = Document(io.BytesIO(content))

        text_parts = []

        # Extract text from paragraphs
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)

        # Extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    if cell.text.strip():
                        row_text.append(cell.text)
                if row_text:
                    text_parts.append(" | ".join(row_text))

        if not text_parts:
            raise TextExtractionError("No text could be extracted from DOCX file.")

        full_text = "\n".join(text_parts)
        logger.info(f"Extracted {len(full_text)} characters from DOCX")

        return full_text.strip()

    except TextExtractionError:
        raise
    except Exception as e:
        logger.error(f"DOCX text extraction failed: {e}", exc_info=True)
        raise TextExtractionError(f"Failed to extract text from DOCX: {str(e)}")


def extract_text_from_txt(content: bytes) -> str:
    """
    Extract text from TXT file.

    Args:
        content: TXT file content as bytes

    Returns:
        Extracted text

    Raises:
        TextExtractionError: If extraction fails
    """
    try:
        # Try UTF-8 first
        text = content.decode("utf-8")
        logger.info(f"Extracted {len(text)} characters from TXT (UTF-8)")
        return text.strip()

    except UnicodeDecodeError:
        # Fallback to latin-1
        try:
            text = content.decode("latin-1")
            logger.warning("TXT file decoded with latin-1 fallback")
            return text.strip()
        except Exception as e:
            logger.error(f"TXT text extraction failed: {e}", exc_info=True)
            raise TextExtractionError(f"Failed to decode text file: {str(e)}")


def extract_text_from_resume(
    content: bytes, file_type: str
) -> Tuple[str, str]:
    """
    Extract text from resume file based on type.

    Args:
        content: File content as bytes
        file_type: File type ('pdf', 'docx', 'txt')

    Returns:
        Tuple of (extracted_text, parsing_status)

    Raises:
        TextExtractionError: If extraction fails
    """
    try:
        if file_type == "pdf":
            text = extract_text_from_pdf(content)
        elif file_type == "docx":
            text = extract_text_from_docx(content)
        elif file_type == "txt":
            text = extract_text_from_txt(content)
        else:
            raise TextExtractionError(f"Unsupported file type: {file_type}")

        # Validate extracted text
        if not text or len(text) < 50:
            raise TextExtractionError(
                "Extracted text is too short. Please ensure the file contains readable text."
            )

        return text, "success"

    except TextExtractionError as e:
        logger.warning(f"Text extraction partially failed: {e}")
        return str(e), "failed"
    except Exception as e:
        logger.error(f"Unexpected error during text extraction: {e}", exc_info=True)
        return f"Unexpected error: {str(e)}", "failed"
