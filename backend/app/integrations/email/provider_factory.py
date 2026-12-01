"""Email discovery provider factory."""

from typing import Dict, Type

from app.core.logging import get_logger
from app.integrations.email.base import EmailDiscoveryProviderBase, ProviderConfigError
from app.integrations.email.website_provider import WebsiteEmailProvider

logger = get_logger(__name__)


class EmailProviderFactory:
    """Factory for creating email discovery providers."""

    _providers: Dict[str, Type[EmailDiscoveryProviderBase]] = {
        "website": WebsiteEmailProvider,
    }

    @classmethod
    def create_provider(cls, provider_name: str) -> EmailDiscoveryProviderBase:
        """
        Create an email discovery provider instance.

        Args:
            provider_name: Name of the provider

        Returns:
            Provider instance

        Raises:
            ProviderConfigError: If provider not found
        """
        provider_class = cls._providers.get(provider_name.lower())

        if not provider_class:
            raise ProviderConfigError(
                f"Unknown email discovery provider: {provider_name}. "
                f"Available providers: {', '.join(cls._providers.keys())}"
            )

        return provider_class()

    @classmethod
    def get_available_providers(cls) -> list[str]:
        """Get list of available provider names."""
        return list(cls._providers.keys())

    @classmethod
    def register_provider(
        cls, name: str, provider_class: Type[EmailDiscoveryProviderBase]
    ) -> None:
        """
        Register a new provider.

        Args:
            name: Provider name
            provider_class: Provider class
        """
        cls._providers[name.lower()] = provider_class
        logger.info(f"Registered email discovery provider: {name}")
