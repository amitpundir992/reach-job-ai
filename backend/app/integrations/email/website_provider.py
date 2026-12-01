"""Company website email discovery provider."""

import re
from typing import Any, Dict, List
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup

from app.core.logging import get_logger
from app.integrations.email.base import (
    DiscoveredEmail,
    EmailDiscoveryParams,
    EmailDiscoveryProviderBase,
    ProviderError,
)

logger = get_logger(__name__)


class WebsiteEmailProvider(EmailDiscoveryProviderBase):
    """Provider for discovering emails from company websites."""

    def __init__(self):
        super().__init__()
        self.timeout = 10.0
        self.max_pages = 5
        
        # Pages to check for contact information
        self.contact_pages = [
            "/contact",
            "/contact-us",
            "/about",
            "/about-us",
            "/team",
            "/leadership",
            "/people",
            "/staff",
        ]

    async def discover_emails(
        self, params: EmailDiscoveryParams
    ) -> List[DiscoveredEmail]:
        """
        Discover emails from company website.

        Args:
            params: Discovery parameters

        Returns:
            List of discovered emails
        """
        if not params.company_website:
            logger.info("No company website provided for email discovery")
            return []

        discovered_emails = []
        visited_urls = set()

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            headers={
                "User-Agent": "ReachJobAI Bot (Contact Discovery)",
            },
        ) as client:
            # Check homepage
            homepage_emails = await self._discover_from_page(
                client, params.company_website, visited_urls, params
            )
            discovered_emails.extend(homepage_emails)

            # Check common contact pages
            base_url = params.company_website.rstrip("/")
            for page_path in self.contact_pages:
                if len(discovered_emails) >= params.max_emails:
                    break

                page_url = urljoin(base_url, page_path)
                if page_url in visited_urls:
                    continue

                page_emails = await self._discover_from_page(
                    client, page_url, visited_urls, params
                )
                discovered_emails.extend(page_emails)

        # Deduplicate by email address
        unique_emails = {}
        for email in discovered_emails:
            if email.email not in unique_emails:
                unique_emails[email.email] = email

        return list(unique_emails.values())[:params.max_emails]

    async def _discover_from_page(
        self,
        client: httpx.AsyncClient,
        url: str,
        visited_urls: set,
        params: EmailDiscoveryParams,
    ) -> List[DiscoveredEmail]:
        """
        Discover emails from a single page.

        Args:
            client: HTTP client
            url: Page URL
            visited_urls: Set of already visited URLs
            params: Discovery parameters

        Returns:
            List of discovered emails
        """
        if url in visited_urls:
            return []

        visited_urls.add(url)

        try:
            response = await client.get(url)
            response.raise_for_status()

            # Only process HTML content
            content_type = response.headers.get("content-type", "").lower()
            if "text/html" not in content_type:
                return []

            html_content = response.text
            soup = BeautifulSoup(html_content, "html.parser")

            # Extract emails
            discovered = []

            # Method 1: Find mailto links
            mailto_emails = self._extract_mailto_links(soup, url)
            discovered.extend(mailto_emails)

            # Method 2: Find email patterns in text
            text_emails = self._extract_emails_from_text(soup, url, html_content)
            discovered.extend(text_emails)

            # Filter by company domain if available
            if params.company_domain:
                discovered = [
                    e for e in discovered
                    if params.company_domain.lower() in e.email.lower()
                ]

            logger.info(f"Discovered {len(discovered)} emails from {url}")
            return discovered

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                logger.debug(f"Page not found: {url}")
            else:
                logger.warning(f"HTTP error fetching {url}: {e}")
            return []
        except httpx.TimeoutException:
            logger.warning(f"Timeout fetching {url}")
            return []
        except Exception as e:
            logger.error(f"Error discovering emails from {url}: {e}")
            return []

    def _extract_mailto_links(
        self, soup: BeautifulSoup, source_url: str
    ) -> List[DiscoveredEmail]:
        """Extract emails from mailto: links."""
        emails = []

        for link in soup.find_all("a", href=True):
            href = link.get("href", "")
            if href.startswith("mailto:"):
                email = href.replace("mailto:", "").strip()
                # Remove query parameters
                email = email.split("?")[0]

                if self._is_valid_email_format(email):
                    # Get context (surrounding text)
                    context = link.get_text(strip=True) or link.get("title", "")
                    parent_text = ""
                    if link.parent:
                        parent_text = link.parent.get_text(strip=True)

                    emails.append(
                        DiscoveredEmail(
                            email=email,
                            source_type="official_website",
                            source_url=source_url,
                            source_title=f"Found in mailto link",
                            evidence_text=f"Link text: {context}. Context: {parent_text[:200]}",
                            confidence_score=0.8,
                        )
                    )

        return emails

    def _extract_emails_from_text(
        self, soup: BeautifulSoup, source_url: str, html_content: str
    ) -> List[DiscoveredEmail]:
        """Extract emails using regex patterns."""
        emails = []

        # Email regex pattern
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'

        # Search in visible text
        visible_text = soup.get_text()
        found_emails = re.findall(email_pattern, visible_text)

        for email in found_emails:
            email = email.lower().strip()

            if not self._is_valid_email_format(email):
                continue

            # Skip common placeholder/example emails
            if self._is_placeholder_email(email):
                continue

            # Find context around email
            context = self._extract_context_around_email(visible_text, email)

            # Determine source type based on URL
            source_type = self._determine_source_type(source_url)

            emails.append(
                DiscoveredEmail(
                    email=email,
                    source_type=source_type,
                    source_url=source_url,
                    source_title=soup.title.string if soup.title else "Company Website",
                    evidence_text=context,
                    confidence_score=0.7,
                )
            )

        return emails

    def _is_valid_email_format(self, email: str) -> bool:
        """Basic email format validation."""
        if not email or len(email) < 5:
            return False

        if email.count("@") != 1:
            return False

        try:
            local, domain = email.split("@")
            if not local or not domain:
                return False
            if "." not in domain:
                return False
            return True
        except ValueError:
            return False

    def _is_placeholder_email(self, email: str) -> bool:
        """Check if email is a placeholder/example."""
        placeholder_patterns = [
            "example.com",
            "example.org",
            "test.com",
            "domain.com",
            "yourcompany.com",
            "yourdomain.com",
            "email.com",
        ]

        email_lower = email.lower()
        return any(pattern in email_lower for pattern in placeholder_patterns)

    def _extract_context_around_email(self, text: str, email: str, context_length: int = 100) -> str:
        """Extract text context around an email address."""
        try:
            index = text.lower().find(email.lower())
            if index == -1:
                return ""

            start = max(0, index - context_length)
            end = min(len(text), index + len(email) + context_length)

            context = text[start:end].strip()
            # Clean up whitespace
            context = " ".join(context.split())
            return context
        except Exception:
            return ""

    def _determine_source_type(self, url: str) -> str:
        """Determine source type from URL."""
        url_lower = url.lower()

        if any(path in url_lower for path in ["/contact", "/contact-us"]):
            return "company_contact_page"
        elif any(path in url_lower for path in ["/about", "/about-us"]):
            return "about_page"
        elif any(path in url_lower for path in ["/team", "/leadership", "/people"]):
            return "team_page"
        else:
            return "official_website"

    def get_provider_name(self) -> str:
        """Get provider name."""
        return "website"

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get rate limit information."""
        return {
            "requests_per_minute": 10,
            "timeout_seconds": self.timeout,
            "max_pages_per_domain": self.max_pages,
        }
