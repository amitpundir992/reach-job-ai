"""GitHub discovery provider."""

import asyncio
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.integrations.discovery.base import (
    DiscoveredCompany,
    DiscoveryProviderBase,
    DiscoverySearchParams,
    ProviderError,
    RateLimitError,
)

logger = get_logger(__name__)


class GitHubProvider(DiscoveryProviderBase):
    """GitHub discovery provider."""

    API_BASE_URL = "https://api.github.com"
    REQUEST_TIMEOUT = 30

    def __init__(self, api_token: Optional[str] = None):
        super().__init__()
        self.api_token = api_token or getattr(settings, "GITHUB_API_TOKEN", None)
        self.session: Optional[httpx.AsyncClient] = None

    def get_provider_name(self) -> str:
        """Get provider name."""
        return "github"

    def get_rate_limit_info(self) -> Dict[str, Any]:
        """Get rate limit information."""
        return {
            "requests_per_hour": 5000 if self.api_token else 60,
            "authenticated": bool(self.api_token),
        }

    async def _get_session(self) -> httpx.AsyncClient:
        """Get or create HTTP session."""
        if self.session is None:
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "ReachJobAI-Discovery/1.0",
            }
            if self.api_token:
                headers["Authorization"] = f"token {self.api_token}"

            self.session = httpx.AsyncClient(
                base_url=self.API_BASE_URL,
                headers=headers,
                timeout=self.REQUEST_TIMEOUT,
            )
        return self.session

    async def discover(self, params: DiscoverySearchParams) -> List[DiscoveredCompany]:
        """
        Discover companies via GitHub API.

        Searches for organizations and repositories using technology keywords.
        """
        try:
            companies = []
            session = await self._get_session()

            # Build search query
            query_parts = []
            if params.technologies:
                query_parts.extend(params.technologies[:3])  # Limit to 3 technologies
            if params.keywords:
                query_parts.extend(params.keywords[:2])  # Limit to 2 keywords

            if not query_parts:
                query_parts = ["software", "developer"]

            # Search for organizations
            search_query = " ".join(query_parts)
            orgs = await self._search_organizations(session, search_query, params.limit // 2)
            companies.extend(orgs)

            # Search for repositories to find companies
            repos = await self._search_repositories(session, search_query, params.limit // 2)
            companies.extend(repos)

            # Deduplicate by external_id
            seen = set()
            unique_companies = []
            for company in companies:
                if company.external_id not in seen:
                    seen.add(company.external_id)
                    unique_companies.append(company)

            return unique_companies[: params.limit]

        except httpx.HTTPStatusError as e:
            if e.response.status_code == 403:
                raise RateLimitError("GitHub API rate limit exceeded") from e
            raise ProviderError(f"GitHub API error: {e}") from e
        except Exception as e:
            logger.error(f"GitHub discovery error: {e}", exc_info=True)
            raise ProviderError(f"GitHub discovery failed: {e}") from e

    async def _search_organizations(
        self, session: httpx.AsyncClient, query: str, limit: int
    ) -> List[DiscoveredCompany]:
        """Search for organizations."""
        companies = []

        try:
            response = await session.get(
                "/search/users",
                params={"q": f"{query} type:org", "per_page": min(limit, 30)},
            )
            response.raise_for_status()
            data = response.json()

            for org in data.get("items", []):
                # Fetch organization details
                org_details = await self._get_organization_details(session, org["login"])
                if org_details:
                    companies.append(org_details)

                # Rate limiting - small delay between requests
                await asyncio.sleep(0.1)

        except Exception as e:
            logger.warning(f"GitHub org search error: {e}")

        return companies

    async def _search_repositories(
        self, session: httpx.AsyncClient, query: str, limit: int
    ) -> List[DiscoveredCompany]:
        """Search for repositories and extract company information."""
        companies = []

        try:
            response = await session.get(
                "/search/repositories",
                params={
                    "q": f"{query} stars:>100",
                    "sort": "stars",
                    "per_page": min(limit, 30),
                },
            )
            response.raise_for_status()
            data = response.json()

            for repo in data.get("items", []):
                owner = repo.get("owner", {})
                if owner.get("type") == "Organization":
                    org_details = await self._get_organization_details(
                        session, owner["login"]
                    )
                    if org_details:
                        companies.append(org_details)

                    await asyncio.sleep(0.1)

        except Exception as e:
            logger.warning(f"GitHub repo search error: {e}")

        return companies

    async def _get_organization_details(
        self, session: httpx.AsyncClient, org_login: str
    ) -> Optional[DiscoveredCompany]:
        """Get detailed organization information."""
        try:
            response = await session.get(f"/orgs/{org_login}")
            response.raise_for_status()
            org = response.json()

            # Extract website domain
            website = org.get("blog") or org.get("html_url")
            if website and not website.startswith("http"):
                website = f"https://{website}"

            # Build technologies from repository topics (would need additional API call)
            technologies = None

            return DiscoveredCompany(
                name=org.get("name") or org.get("login"),
                website=website,
                description=org.get("description"),
                headquarters=org.get("location"),
                company_size=self._estimate_company_size(org.get("public_repos", 0)),
                provider="github",
                source_url=org.get("html_url"),
                external_id=str(org.get("id")),
                raw_metadata={
                    "login": org.get("login"),
                    "public_repos": org.get("public_repos"),
                    "followers": org.get("followers"),
                    "created_at": org.get("created_at"),
                },
                confidence_score=0.7 if org.get("blog") else 0.5,
            )

        except Exception as e:
            logger.warning(f"Failed to get org details for {org_login}: {e}")
            return None

    def _estimate_company_size(self, public_repos: int) -> str:
        """Estimate company size based on public repositories."""
        if public_repos >= 100:
            return "Large (100+ repos)"
        elif public_repos >= 20:
            return "Medium (20-100 repos)"
        elif public_repos >= 5:
            return "Small (5-20 repos)"
        else:
            return "Startup (<5 repos)"

    async def close(self):
        """Close the HTTP session."""
        if self.session:
            await self.session.aclose()
            self.session = None
