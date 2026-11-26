"""Utilities for data normalization."""

import re
from urllib.parse import urlparse
from typing import Optional


def normalize_company_name(name: str) -> str:
    """
    Normalize company name for comparison.

    Args:
        name: Company name

    Returns:
        Normalized company name
    """
    if not name:
        return ""

    # Convert to lowercase
    normalized = name.lower()

    # Remove common suffixes
    suffixes = [
        r"\s+inc\.?$",
        r"\s+llc\.?$",
        r"\s+ltd\.?$",
        r"\s+corporation$",
        r"\s+corp\.?$",
        r"\s+company$",
        r"\s+co\.?$",
        r"\s+gmbh$",
        r"\s+ag$",
        r"\s+sa$",
        r"\s+plc$",
    ]
    for suffix in suffixes:
        normalized = re.sub(suffix, "", normalized, flags=re.IGNORECASE)

    # Remove special characters except spaces and hyphens
    normalized = re.sub(r"[^a-z0-9\s\-]", "", normalized)

    # Replace multiple spaces with single space
    normalized = re.sub(r"\s+", " ", normalized)

    # Trim whitespace
    normalized = normalized.strip()

    return normalized


def normalize_domain(url: str) -> Optional[str]:
    """
    Extract and normalize domain from URL.

    Args:
        url: Website URL

    Returns:
        Normalized domain or None
    """
    if not url:
        return None

    try:
        # Ensure URL has a scheme
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        # Parse URL
        parsed = urlparse(url)
        domain = parsed.netloc.lower()

        # Remove www prefix
        if domain.startswith("www."):
            domain = domain[4:]

        # Remove port
        if ":" in domain:
            domain = domain.split(":")[0]

        return domain if domain else None

    except Exception:
        return None


def extract_domain_from_url(url: str) -> Optional[str]:
    """
    Extract domain from URL without normalization.

    Args:
        url: Website URL

    Returns:
        Domain or None
    """
    if not url:
        return None

    try:
        # Ensure URL has a scheme
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"

        parsed = urlparse(url)
        return parsed.netloc.lower() if parsed.netloc else None

    except Exception:
        return None


def normalize_person_name(name: str) -> str:
    """
    Normalize person name for comparison.

    Args:
        name: Person's full name

    Returns:
        Normalized name
    """
    if not name:
        return ""

    # Convert to lowercase and strip
    normalized = name.lower().strip()

    # Remove titles
    titles = [
        r"^mr\.?\s+",
        r"^mrs\.?\s+",
        r"^ms\.?\s+",
        r"^dr\.?\s+",
        r"^prof\.?\s+",
        r"^professor\s+",
    ]
    for title in titles:
        normalized = re.sub(title, "", normalized, flags=re.IGNORECASE)

    # Remove suffixes
    suffixes = [
        r"\s+jr\.?$",
        r"\s+sr\.?$",
        r"\s+ii$",
        r"\s+iii$",
        r"\s+iv$",
        r"\s+phd\.?$",
        r"\s+md\.?$",
    ]
    for suffix in suffixes:
        normalized = re.sub(suffix, "", normalized, flags=re.IGNORECASE)

    # Remove special characters except spaces and hyphens
    normalized = re.sub(r"[^\w\s\-]", "", normalized)

    # Collapse multiple spaces
    normalized = re.sub(r"\s+", " ", normalized)

    return normalized.strip()
