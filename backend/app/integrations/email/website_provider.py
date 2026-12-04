"""Company website email discovery provider."""

import ipaddress
import re
import socket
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


# SSRF Protection - Blocked IP ranges
BLOCKED_IP_RANGES = [
    # Loopback
    ipaddress.IPv4Network("127.0.0.0/8"),
    ipaddress.IPv6Network("::1/128"),
    # Private IPv4
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    # Link-local
    ipaddress.IPv4Network("169.254.0.0/16"),
    ipaddress.IPv6Network("fe80::/10"),
    # Private IPv6
    ipaddress.IPv6Network("fc00::/7"),
    # Multicast
    ipaddress.IPv4Network("224.0.0.0/4"),
    ipaddress.IPv6Network("ff00::/8"),
    # Cloud metadata endpoints
    ipaddress.IPv4Network("169.254.169.254/32"),  # AWS, GCP, Azure metadata
]

# Blocked hostnames
BLOCKED_HOSTNAMES = [
    "localhost",
    "metadata.google.internal",
    "169.254.169.254",
]


def is_ip_blocked(ip_str: str) -> bool:
    """
    Check if an IP address is in a blocked range.
    
    Args:
        ip_str: IP address string
        
    Returns:
        True if blocked, False otherwise
    """
    try:
        ip = ipaddress.ip_address(ip_str)
        for blocked_range in BLOCKED_IP_RANGES:
            if ip in blocked_range:
                return True
        return False
    except ValueError:
        # Invalid IP format
        return True


def validate_url_safety(url: str) -> tuple[bool, str]:
    """
    Validate that a URL is safe to request (SSRF protection).
    
    Args:
        url: URL to validate
        
    Returns:
        Tuple of (is_safe, error_message)
    """
    try:
        parsed = urlparse(url)
        
        # Only allow HTTP and HTTPS
        if parsed.scheme not in ["http", "https"]:
            return False, f"Unsupported URL scheme: {parsed.scheme}"
        
        hostname = parsed.hostname
        if not hostname:
            return False, "No hostname in URL"
        
        # Check blocked hostnames
        if hostname.lower() in BLOCKED_HOSTNAMES:
            return False, f"Blocked hostname: {hostname}"
        
        # Resolve hostname to IP and check
        try:
            ip_addresses = socket.getaddrinfo(hostname, None, socket.AF_UNSPEC, socket.SOCK_STREAM)
            for addr_info in ip_addresses:
                ip_str = addr_info[4][0]
                if is_ip_blocked(ip_str):
                    return False, f"Blocked IP address: {ip_str} for {hostname}"
        except socket.gaierror:
            return False, f"Cannot resolve hostname: {hostname}"
        
        return True, ""
        
    except Exception as e:
        return False, f"URL validation error: {str(e)}"


class WebsiteEmailProvider(EmailDiscoveryProviderBase):
    """Provider for discovering emails from company websites."""

    def __init__(self):
        super().__init__()
        self.timeout = 10.0
        self.max_pages = 5
        self.max_response_size = 5 * 1024 * 1024  # 5MB
        self.max_redirects = 3
        self.requests_per_domain = {}  # Track request counts per domain
        self.max_requests_per_domain = 10
        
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

        # Validate URL safety (SSRF protection)
        is_safe, error_msg = validate_url_safety(params.company_website)
        if not is_safe:
            logger.warning(f"Blocked unsafe URL: {params.company_website} - {error_msg}")
            raise ProviderError(f"URL validation failed: {error_msg}")

        discovered_emails = []
        visited_urls = set()
        
        # Track domain request count
        domain = urlparse(params.company_website).hostname
        if domain not in self.requests_per_domain:
            self.requests_per_domain[domain] = 0

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=False,  # Manual redirect handling for security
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
                
                # Check domain request limit
                if self.requests_per_domain.get(domain, 0) >= self.max_requests_per_domain:
                    logger.warning(f"Reached request limit for domain: {domain}")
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

        # Validate URL before each request (including after redirects)
        is_safe, error_msg = validate_url_safety(url)
        if not is_safe:
            logger.warning(f"Skipping unsafe URL: {url} - {error_msg}")
            return []

        visited_urls.add(url)
        
        # Track domain requests
        domain = urlparse(url).hostname
        self.requests_per_domain[domain] = self.requests_per_domain.get(domain, 0) + 1

        try:
            # Manual redirect handling for security
            redirects_followed = 0
            current_url = url
            
            while redirects_followed < self.max_redirects:
                response = await client.get(current_url)
                
                # Handle redirects manually
                if response.status_code in (301, 302, 303, 307, 308):
                    redirect_url = response.headers.get("location")
                    if not redirect_url:
                        break
                    
                    # Resolve relative redirects
                    redirect_url = urljoin(current_url, redirect_url)
                    
                    # Validate redirect target
                    is_safe, error_msg = validate_url_safety(redirect_url)
                    if not is_safe:
                        logger.warning(f"Blocked redirect to unsafe URL: {redirect_url} - {error_msg}")
                        return []
                    
                    current_url = redirect_url
                    redirects_followed += 1
                    continue
                
                # Success - process response
                response.raise_for_status()
                break
            
            # Check response size
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > self.max_response_size:
                logger.warning(f"Response too large: {content_length} bytes from {url}")
                return []

            # Only process HTML content
            content_type = response.headers.get("content-type", "").lower()
            if "text/html" not in content_type:
                return []

            html_content = response.text
            
            # Double-check actual content size
            if len(html_content) > self.max_response_size:
                logger.warning(f"Response content too large: {len(html_content)} bytes from {url}")
                return []
            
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
