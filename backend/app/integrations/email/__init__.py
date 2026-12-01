"""Email discovery integrations."""

from app.integrations.email.base import (
    DiscoveredEmail,
    EmailDiscoveryParams,
    EmailDiscoveryProviderBase,
    ProviderConfigError,
    ProviderError,
    RateLimitError,
)
from app.integrations.email.provider_factory import EmailProviderFactory
from app.integrations.email.website_provider import WebsiteEmailProvider

__all__ = [
    "DiscoveredEmail",
    "EmailDiscoveryParams",
    "EmailDiscoveryProviderBase",
    "EmailProviderFactory",
    "ProviderConfigError",
    "ProviderError",
    "RateLimitError",
    "WebsiteEmailProvider",
]
