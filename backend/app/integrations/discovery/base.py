"""Base provider interface for company discovery."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class DiscoveredCompany:
    """Normalized discovered company data."""

    name: str
    website: Optional[str] = None
    description: Optional[str] = None
    industry: Optional[str] = None
    company_size: Optional[str] = None
    headquarters: Optional[str] = None
    country: Optional[str] = None
    careers_url: Optional[str] = None
    technologies: Optional[Dict[str, Any]] = None
    provider: str = ""
    source_url: Optional[str] = None
    external_id: Optional[str] = None
    raw_metadata: Optional[Dict[str, Any]] = None
    confidence_score: float = 0.5


@dataclass
class DiscoverySearchParams:
    """Discovery search parameters."""

    technologies: Optional[List[str]] = None
    locations: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    limit: int = 50


class DiscoveryProviderBase(ABC):
    """Base class for discovery providers."""

    def __init__(self):
        self.provider_name = self.__class__.__name__.lower().replace("provider", "")

    @abstractmethod
    async def discover(self, params: DiscoverySearchParams) -> List[DiscoveredCompany]:
        """
        Discover companies based on search parameters.

        Args:
            params: Search parameters

        Returns:
            List of discovered companies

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
