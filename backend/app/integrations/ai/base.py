"""Base AI provider interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict


@dataclass
class AIGenerationResult:
    """Result from AI generation."""

    content: Dict[str, Any]
    model: str
    provider: str
    tokens_used: int | None = None
    finish_reason: str | None = None


class AIProviderBase(ABC):
    """Abstract base class for AI providers."""

    @abstractmethod
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_schema: Dict[str, Any],
        temperature: float = 0.7,
        timeout: int = 30,
    ) -> AIGenerationResult:
        """
        Generate structured output from AI.

        Args:
            system_prompt: System instructions
            user_prompt: User content/context
            response_schema: JSON schema for expected response
            temperature: Generation temperature (0.0-1.0)
            timeout: Request timeout in seconds

        Returns:
            AIGenerationResult with structured content

        Raises:
            AIProviderError: If generation fails
        """
        pass


class AIProviderError(Exception):
    """Base exception for AI provider errors."""

    pass


class AITimeoutError(AIProviderError):
    """Exception raised when AI generation times out."""

    pass


class AIValidationError(AIProviderError):
    """Exception raised when AI output doesn't match schema."""

    pass


class AIQuotaError(AIProviderError):
    """Exception raised when API quota is exceeded."""

    pass
