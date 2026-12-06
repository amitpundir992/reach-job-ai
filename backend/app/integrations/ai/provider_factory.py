"""AI provider factory."""

from app.core.config import settings
from app.integrations.ai.base import AIProviderBase, AIProviderError
from app.integrations.ai.gemini_provider import GeminiProvider


class AIProviderFactory:
    """Factory for creating AI provider instances."""

    @staticmethod
    def create_provider(provider_name: str = "gemini") -> AIProviderBase:
        """
        Create an AI provider instance.

        Args:
            provider_name: Name of the provider ('gemini', 'openai', etc.)

        Returns:
            AIProviderBase instance

        Raises:
            AIProviderError: If provider not supported
        """
        if provider_name == "gemini":
            return GeminiProvider()
        else:
            raise AIProviderError(f"Unsupported AI provider: {provider_name}")

    @staticmethod
    def get_default_provider() -> AIProviderBase:
        """
        Get the default AI provider.

        Returns:
            AIProviderBase instance
        """
        return AIProviderFactory.create_provider("gemini")
