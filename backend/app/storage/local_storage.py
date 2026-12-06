"""Local filesystem storage backend."""

import os
from pathlib import Path
from typing import Optional

import aiofiles

from app.core.config import settings
from app.core.logging import get_logger
from app.storage.base import StorageBackend, StorageError

logger = get_logger(__name__)


class LocalFileStorage(StorageBackend):
    """Local filesystem storage implementation."""

    def __init__(self, base_dir: Optional[str] = None):
        """
        Initialize local file storage.

        Args:
            base_dir: Base directory for file storage. Defaults to ./storage
        """
        if base_dir is None:
            # Default to storage directory in backend root
            base_dir = os.path.join(os.getcwd(), "storage")

        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Local file storage initialized at: {self.base_dir}")

    def _get_file_path(self, storage_key: str) -> Path:
        """
        Get full file path from storage key.

        Args:
            storage_key: Storage key (relative path)

        Returns:
            Full file path
        """
        # Ensure storage_key doesn't escape base_dir (security)
        file_path = (self.base_dir / storage_key).resolve()

        if not str(file_path).startswith(str(self.base_dir.resolve())):
            raise StorageError(f"Invalid storage key: {storage_key}")

        return file_path

    def _get_storage_key(self, user_id: str, file_id: str, category: str = "resumes") -> str:
        """
        Generate storage key for a file.

        Args:
            user_id: User ID
            file_id: File ID (UUID)
            category: Storage category (e.g., 'resumes')

        Returns:
            Storage key (relative path)
        """
        return f"{category}/{user_id}/{file_id}"

    async def save_file(
        self, file_id: str, content: bytes, user_id: str
    ) -> str:
        """
        Save file content to local storage.

        Args:
            file_id: Unique file identifier
            content: File content as bytes
            user_id: User ID for scoping storage

        Returns:
            Storage key for retrieval
        """
        storage_key = self._get_storage_key(user_id, file_id)
        file_path = self._get_file_path(storage_key)

        try:
            # Create user directory if it doesn't exist
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Write file asynchronously
            async with aiofiles.open(file_path, "wb") as f:
                await f.write(content)

            logger.info(f"File saved successfully: {storage_key}")
            return storage_key

        except Exception as e:
            logger.error(f"Failed to save file {storage_key}: {e}")
            raise StorageError(f"Failed to save file: {e}")

    async def get_file(self, storage_key: str) -> bytes:
        """
        Retrieve file content from local storage.

        Args:
            storage_key: Storage key

        Returns:
            File content as bytes

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        file_path = self._get_file_path(storage_key)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {storage_key}")

        try:
            async with aiofiles.open(file_path, "rb") as f:
                content = await f.read()

            logger.debug(f"File retrieved successfully: {storage_key}")
            return content

        except Exception as e:
            logger.error(f"Failed to retrieve file {storage_key}: {e}")
            raise StorageError(f"Failed to retrieve file: {e}")

    async def delete_file(self, storage_key: str) -> None:
        """
        Delete file from local storage.

        Args:
            storage_key: Storage key

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        file_path = self._get_file_path(storage_key)

        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {storage_key}")

        try:
            file_path.unlink()
            logger.info(f"File deleted successfully: {storage_key}")

        except Exception as e:
            logger.error(f"Failed to delete file {storage_key}: {e}")
            raise StorageError(f"Failed to delete file: {e}")

    async def file_exists(self, storage_key: str) -> bool:
        """
        Check if file exists in local storage.

        Args:
            storage_key: Storage key

        Returns:
            True if file exists, False otherwise
        """
        file_path = self._get_file_path(storage_key)
        return file_path.exists()


# Global storage instance (lazy initialization)
_storage_instance: Optional[LocalFileStorage] = None


def get_storage() -> LocalFileStorage:
    """
    Get global storage instance.

    Returns:
        Storage backend instance
    """
    global _storage_instance

    if _storage_instance is None:
        _storage_instance = LocalFileStorage()

    return _storage_instance
