"""Base storage backend interface."""

from abc import ABC, abstractmethod
from typing import BinaryIO


class StorageBackend(ABC):
    """Abstract base class for file storage backends."""

    @abstractmethod
    async def save_file(
        self, file_id: str, content: bytes, user_id: str
    ) -> str:
        """
        Save file content to storage.

        Args:
            file_id: Unique file identifier
            content: File content as bytes
            user_id: User ID for scoping storage

        Returns:
            Storage key/path for retrieval
        """
        pass

    @abstractmethod
    async def get_file(self, storage_key: str) -> bytes:
        """
        Retrieve file content from storage.

        Args:
            storage_key: Storage key/path

        Returns:
            File content as bytes

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        pass

    @abstractmethod
    async def delete_file(self, storage_key: str) -> None:
        """
        Delete file from storage.

        Args:
            storage_key: Storage key/path

        Raises:
            FileNotFoundError: If file doesn't exist
        """
        pass

    @abstractmethod
    async def file_exists(self, storage_key: str) -> bool:
        """
        Check if file exists in storage.

        Args:
            storage_key: Storage key/path

        Returns:
            True if file exists, False otherwise
        """
        pass


class StorageError(Exception):
    """Base exception for storage operations."""

    pass


class FileNotFoundError(StorageError):
    """Exception raised when file is not found."""

    pass


class StorageQuotaError(StorageError):
    """Exception raised when storage quota is exceeded."""

    pass
