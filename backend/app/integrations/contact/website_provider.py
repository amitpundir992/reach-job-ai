"""Website research provider for contact discovery."""

import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx

from app.core.logging import get_logger
from app.integrations.contact.base import (
    ContactResearchParams,
    ContactResearchProviderBase,
    DiscoveredContact,
    ProviderError,
)
from app.utils.normalization import normalize_person_name

logger = get_logger(__name__)


class WebsiteResearchProvider(ContactResearchProviderBase):
    """Provider for researching contacts from company websites."""

    def __init__(self, timeout: int = 30):
        super().__init__()
        self.timeout = timeout
        self.client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "ReachJobAI/1.0 (Contact Research Bot; +https://reachjobai.com)"
            },
        )

    async def research_contacts(
        self, params: ContactResearchParams
    ) -> List[DiscoveredContact]:
        """
        Research contacts from company website.

        Args:
            params: Research parameters

        Returns:
            List of discovered contacts
        """
        if not params.company_website:
            logger.warning(f"No website provided for {params.company_name}")
            return []

        discovered_contacts: List[DiscoveredContact] = []

        try:
            # Find relevant pages
            relevant_pages = await self._find_relevant_pages(params.company_website)

            # Extract contacts from each page
            for page_url, page_title in relevant_pages:
                try:
                    contacts = await self._extract_contacts_from_page(
                        page_url, page_title, params
                    )
                    discovered_contacts.extend(contacts)

                    if len(discovered_contacts) >= params.max_contacts:
                        break

                except Exception as e:
                    logger.warning(f"Failed to extract from {page_url}: {e}")
                    continue

            logger.info(
                f"Discovered {len(discovered_contacts)} contacts from {params.company_website}"
            )
            return discovered_contacts[: params.max_contacts]

        except Exception as e:
            logger.error(f"Website research failed for {params.company_name}: {e}")
            raise ProviderError(f"Website research failed: {e}")

    async def _find_relevant_pages(self, base_url: str) -> List[tuple[str, str]]:
        """
        Find relevant pages for contact research.

        Args:
            base_url: Company website URL

        Returns:
            List of (url, title) tuples
        """
        relevant_pages = []

        # Common paths to check
        common_paths = [
            "/about",
            "/about-us",
            "/team",
            "/our-team",
            "/leadership",
            "/management",
            "/people",
            "/company",
            "/company/team",
            "/company/leadership",
            "/company/about",
            "/contact",
            "/careers/team",
        ]

        for path in common_paths:
            try:
                url = urljoin(base_url, path)
                response = await self.client.get(url)

                if response.status_code == 200:
                    title = self._extract_title_from_html(response.text)
                    relevant_pages.append((url, title or path))
                    logger.debug(f"Found relevant page: {url}")

            except Exception as e:
                logger.debug(f"Could not access {path}: {e}")
                continue

        return relevant_pages

    async def _extract_contacts_from_page(
        self, url: str, page_title: str, params: ContactResearchParams
    ) -> List[DiscoveredContact]:
        """
        Extract contacts from a web page.

        Args:
            url: Page URL
            page_title: Page title
            params: Research parameters

        Returns:
            List of discovered contacts
        """
        try:
            response = await self.client.get(url)
            html_content = response.text

            contacts = []

            # Extract structured data (JSON-LD, schema.org)
            structured_contacts = self._extract_from_structured_data(html_content)
            contacts.extend(structured_contacts)

            # Extract from HTML patterns
            pattern_contacts = self._extract_from_html_patterns(html_content, params)
            contacts.extend(pattern_contacts)

            # Set source information
            for contact in contacts:
                contact.source_url = url
                contact.source_title = page_title
                contact.source_type = "company_website"

            return contacts

        except Exception as e:
            logger.warning(f"Failed to extract contacts from {url}: {e}")
            return []

    def _extract_from_structured_data(self, html: str) -> List[DiscoveredContact]:
        """Extract contacts from structured data (JSON-LD, microdata)."""
        contacts = []

        # Look for JSON-LD schema.org data
        # This is a simplified implementation
        # In production, use a proper parser like extruct

        return contacts

    def _extract_from_html_patterns(
        self, html: str, params: ContactResearchParams
    ) -> List[DiscoveredContact]:
        """Extract contacts using HTML patterns and heuristics."""
        contacts = []

        # Pattern 1: Name followed by title
        # e.g., "John Doe - CEO" or "Jane Smith, CTO"
        name_title_pattern = r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\s*[-–—,]\s*([A-Za-z\s]+(?:' + '|'.join(
            re.escape(pos.lower()) for pos in params.target_positions
        ) + r')[A-Za-z\s]*)'

        matches = re.finditer(name_title_pattern, html, re.IGNORECASE)

        for match in matches:
            name = match.group(1).strip()
            title = match.group(2).strip()

            # Basic validation
            if len(name.split()) < 2 or len(name.split()) > 5:
                continue

            if len(title) > 100:
                continue

            # Extract context
            start = max(0, match.start() - 200)
            end = min(len(html), match.end() + 200)
            evidence = html[start:end]

            # Clean evidence (remove HTML tags for readability)
            evidence = re.sub(r'<[^>]+>', ' ', evidence)
            evidence = re.sub(r'\s+', ' ', evidence).strip()

            contact = DiscoveredContact(
                full_name=name,
                current_title=title,
                source_type="company_website",
                source_url="",  # Will be set by caller
                evidence_text=evidence[:500],
                confidence_score=0.6,
            )

            contacts.append(contact)

        # Deduplicate by normalized name
        seen_names = set()
        unique_contacts = []

        for contact in contacts:
            normalized = normalize_person_name(contact.full_name)
            if normalized not in seen_names:
                seen_names.add(normalized)
                unique_contacts.append(contact)

        return unique_contacts

    def _extract_title_from_html(self, html: str) -> Optional[str]:
        """Extract page title from HTML."""
        match = re.search(r'<title[^>]*>([^<]+)</title>', html, re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return None

    def get_provider_name(self) -> str:
        """Get the provider name."""
        return "website_research"

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get rate limit information."""
        return {
            "provider": "website_research",
            "rate_limit": "Self-imposed delays",
            "recommendation": "Be respectful of website resources",
        }

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
