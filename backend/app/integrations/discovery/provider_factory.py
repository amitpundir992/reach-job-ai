"""Provider factory for discovery services."""

from typing import Optional

from app.core.logging import get_logger
from app.integrations.discovery.base import DiscoveryProviderBase, ProviderConfigError
from app.integrations.discovery.github_provider import GitHubProvider
from app.integrations.discovery.hackernews_provider import HackerNewsProvider

logger = get_logger(__name__)


class ProviderFactory:
    """Factory for creating discovery providers."""

    @staticmethod
    def create_provider(provider_name: str, **kwargs) -> DiscoveryProviderBase:
        """
        Create a discovery provider instance.

        Args:
            provider_name: Name of the provider
            **kwargs: Provider-specific configuration

        Returns:
            Provider instance

        Raises:
            ProviderConfigError: If provider is not supported
        """
        provider_name = provider_name.lower()

        if provider_name == "github":
            return GitHubProvider(api_token=kwargs.get("api_token"))
        elif provider_name == "hackernews":
            return HackerNewsProvider()
        elif provider_name == "jobfeed":
            # Placeholder for job feed provider
            raise ProviderConfigError("Job feed provider not yet implemented")
        elif provider_name == "website":
            # Placeholder for website scraping provider
            raise ProviderConfigError("Website provider not yet implemented")
        else:
            raise ProviderConfigError(
                f"Unknown provider: {provider_name}. "
                f"Supported providers: github, hackernews"
            )

    @staticmethod
    def get_supported_providers() -> list[str]:
        """Get list of supported provider names."""
        return ["github", "hackernews"]
