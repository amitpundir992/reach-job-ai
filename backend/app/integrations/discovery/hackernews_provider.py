"""Hacker News discovery provider."""

import asyncio
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.logging import get_logger
from app.integrations.discovery.base import (
    DiscoveredCompany,
    DiscoveryProviderBase,
    DiscoverySearchParams,
    ProviderError,
)

logger = get_logger(__name__)


class HackerNewsProvider(DiscoveryProviderBase):
    """Hacker News discovery provider."""

    API_BASE_URL = "https://hacker-news.firebaseio.com/v0"
    REQUEST_TIMEOUT = 30

    def __init__(self):
        super().__init__()
        self.session: Optional[httpx.AsyncClient] = None

    def get_provider_name(self) -> str:
        """Get provider name."""
        return "hackernews"

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get rate limit information."""
        return {
            "note": "No explicit rate limits, but be respectful",
            "requests_per_hour": "unlimited",
        }

    async def _get_session(self) -> httpx.AsyncClient:
        """Get or create HTTP session."""
        if self.session is None:
            self.session = httpx.AsyncClient(
                base_url=self.API_BASE_URL,
                timeout=self.REQUEST_TIMEOUT,
            )
        return self.session

    async def discover(self, params: DiscoverySearchParams) -> List[DiscoveredCompany]:
        """
        Discover companies via Hacker News API.

        Searches for Show HN, Ask HN hiring, and job posts.
        """
        try:
            companies = []
            session = await self._get_session()

            # Get top stories
            response = await session.get("/topstories.json")
            response.raise_for_status()
            story_ids = response.json()

            # Analyze stories to find company mentions
            search_terms = self._build_search_terms(params)
            companies = await self._analyze_stories(
                session, story_ids[: params.limit * 3], search_terms, params.limit
            )

            return companies

        except Exception as e:
            logger.error(f"HackerNews discovery error: {e}", exc_info=True)
            raise ProviderError(f"HackerNews discovery failed: {e}") from e

    def _build_search_terms(self, params: DiscoverySearchParams) -> List[str]:
        """Build search terms from parameters."""
        terms = []

        if params.technologies:
            terms.extend([tech.lower() for tech in params.technologies])
        if params.keywords:
            terms.extend([kw.lower() for kw in params.keywords])

        # Add common hiring/startup keywords
        terms.extend(["hiring", "show hn", "launch", "startup", "jobs"])

        return list(set(terms))

    async def _analyze_stories(
        self,
        session: httpx.AsyncClient,
        story_ids: List[int],
        search_terms: List[str],
        limit: int,
    ) -> List[DiscoveredCompany]:
        """Analyze HN stories to find companies."""
        companies = []
        seen_domains = set()

        for story_id in story_ids:
            if len(companies) >= limit:
                break

            try:
                # Get story details
                response = await session.get(f"/item/{story_id}.json")
                response.raise_for_status()
                story = response.json()

                if not story:
                    continue

                # Check if story matches search terms
                title = (story.get("title") or "").lower()
                text = (story.get("text") or "").lower()
                url = story.get("url") or ""

                # Look for relevant posts
                is_show_hn = "show hn" in title
                is_hiring = "hiring" or "jobs" in title
                is_launch = any(term in title for term in ["launch", "introducing", "released"])
                has_tech = any(term in title or term in text for term in search_terms)

                if (is_show_hn or is_hiring or is_launch) and (has_tech or not search_terms):
                    company = self._extract_company_from_story(story, seen_domains)
                    if company:
                        companies.append(company)
                        seen_domains.add(company.external_id)

                # Small delay to be respectful
                await asyncio.sleep(0.05)

            except Exception as e:
                logger.debug(f"Error analyzing story {story_id}: {e}")
                continue

        return companies

    def _extract_company_from_story(
        self, story: Dict[str, Any], seen_domains: set
    ) -> Optional[DiscoveredCompany]:
        """Extract company information from HN story."""
        try:
            title = story.get("title", "")
            text = story.get("text", "")
            url = story.get("url")

            # Extract domain from URL
            domain = None
            website = None
            if url:
                parsed = urlparse(url)
                domain = parsed.netloc
                if domain and domain not in seen_domains:
                    website = f"{parsed.scheme}://{domain}"

            if not domain or domain in seen_domains:
                return None

            # Extract company name from title
            name = self._extract_company_name(title)
            if not name:
                name = domain

            # Extract description from text or title
            description = self._clean_text(text) if text else title

            return DiscoveredCompany(
                name=name,
                website=website,
                description=description[:500] if description else None,
                provider="hackernews",
                source_url=f"https://news.ycombinator.com/item?id={story.get('id')}",
                external_id=domain,
                raw_metadata={
                    "story_id": story.get("id"),
                    "score": story.get("score"),
                    "time": story.get("time"),
                    "by": story.get("by"),
                },
                confidence_score=0.6,
            )

        except Exception as e:
            logger.debug(f"Error extracting company from story: {e}")
            return None

    def _extract_company_name(self, title: str) -> str:
        """Extract company name from title."""
        # Remove common prefixes
        title = re.sub(r"^(Show HN:|Ask HN:|Launch HN:)", "", title, flags=re.IGNORECASE)
        title = title.strip()

        # Try to extract name before common separators
        for separator in [" – ", " - ", " | ", ": "]:
            if separator in title:
                name = title.split(separator)[0].strip()
                if len(name) > 2:
                    return name

        # Return first few words
        words = title.split()[:4]
        return " ".join(words)

    def _clean_text(self, text: str) -> str:
        """Clean HTML and formatting from text."""
        # Remove HTML tags
        text = re.sub(r"<[^>]+>", "", text)
        # Remove extra whitespace
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    async def close(self):
        """Close the HTTP session."""
        if self.session:
            await self.session.aclose()
            self.session = None
