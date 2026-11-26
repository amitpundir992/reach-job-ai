"""Base provider interface for contact research."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DiscoveredContact:
    """Normalized discovered contact data."""

    full_name: str
    current_title: str
    source_type: str
    source_url: str
    source_title: Optional[str] = None
    evidence_text: Optional[str] = None
    professional_summary: Optional[str] = None
    linkedin_url: Optional[str] = None
    professional_website: Optional[str] = None
    location: Optional[str] = None
    department: Optional[str] = None
    confidence_score: float = 0.5
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ContactResearchParams:
    """Contact research parameters."""

    company_name: str
    company_website: Optional[str] = None
    target_positions: List[str] = field(default_factory=list)
    max_contacts: int = 20


class ContactResearchProviderBase(ABC):
    """Base class for contact research providers."""

    def __init__(self):
        self.provider_name = self.__class__.__name__.lower().replace("provider", "")

    @abstractmethod
    async def research_contacts(
        self, params: ContactResearchParams
    ) -> List[DiscoveredContact]:
        """
        Research contacts for a company.

        Args:
            params: Research parameters

        Returns:
            List of discovered contacts

        Raises:
            ProviderError: If research fails
        """
        pass

    @abstractmethod
    def get_provider_name(self) -> str:
        """Get the provider name."""
        pass

    @abstractmethod
    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get rate limit information."""
        pass


class ProviderError(Exception):
    """Base exception for provider errors."""

    pass


class RateLimitError(ProviderError):
    """Exception for rate limit errors."""

    pass


class ProviderConfigError(ProviderError):
    """Exception for provider configuration errors."""

    pass
