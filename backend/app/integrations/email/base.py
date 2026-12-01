"""Base provider interface for email discovery."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class DiscoveredEmail:
    """Normalized discovered email data."""

    email: str
    source_type: str
    source_url: str
    source_title: Optional[str] = None
    evidence_text: Optional[str] = None
    confidence_score: float = 0.5
    contact_name: Optional[str] = None
    contact_title: Optional[str] = None
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EmailDiscoveryParams:
    """Email discovery parameters."""

    company_name: str
    company_website: Optional[str] = None
    company_domain: Optional[str] = None
    contact_name: Optional[str] = None
    max_emails: int = 10


class EmailDiscoveryProviderBase(ABC):
    """Base class for email discovery providers."""

    def __init__(self):
        self.provider_name = self.__class__.__name__.lower().replace("provider", "")

    @abstractmethod
    async def discover_emails(
        self, params: EmailDiscoveryParams
    ) -> List[DiscoveredEmail]:
        """
        Discover email addresses for a company or contact.

        Args:
            params: Discovery parameters

        Returns:
            List of discovered emails

        Raises:
            ProviderError: If discovery fails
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
