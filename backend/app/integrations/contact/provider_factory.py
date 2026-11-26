"""Factory for creating contact research providers."""

from typing import Dict, Type

from app.core.logging import get_logger
from app.integrations.contact.base import ContactResearchProviderBase, ProviderConfigError
from app.integrations.contact.website_provider import WebsiteResearchProvider

logger = get_logger(__name__)


class ContactProviderFactory:
    """Factory for creating contact research providers."""

    _providers: Dict[str, Type[ContactResearchProviderBase]] = {
        "website": WebsiteResearchProvider,
    }

    @classmethod
    def create_provider(cls, provider_name: str) -> ContactResearchProviderBase:
        """
        Create a contact research provider instance.

        Args:
            provider_name: Name of the provider

        Returns:
            Provider instance

        Raises:
            ProviderConfigError: If provider not found
        """
        provider_class = cls._providers.get(provider_name.lower())

        if not provider_class:
            available = ", ".join(cls._providers.keys())
            raise ProviderConfigError(
                f"Unknown provider: {provider_name}. Available: {available}"
            )

        try:
            return provider_class()
        except Exception as e:
            logger.error(f"Failed to create provider {provider_name}: {e}")
            raise ProviderConfigError(f"Failed to create provider {provider_name}: {e}")

    @classmethod
    def get_available_providers(cls) -> list[str]:
        """Get list of available provider names."""
        return list(cls._providers.keys())

    @classmethod
    def register_provider(
        cls, name: str, provider_class: Type[ContactResearchProviderBase]
    ) -> None:
        """
        Register a new provider.

        Args:
            name: Provider name
            provider_class: Provider class
        """
        cls._providers[name.lower()] = provider_class
        logger.info(f"Registered contact research provider: {name}")
