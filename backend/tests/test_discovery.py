"""Tests for discovery functionality."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.company import Company, CompanySource, DiscoveryRun
from app.repositories.company_repository import CompanyRepository
from app.utils.normalization import normalize_company_name, normalize_domain


class TestNormalization:
    """Test normalization utilities."""

    def test_normalize_company_name_basic(self):
        """Test basic company name normalization."""
        assert normalize_company_name("Acme Inc.") == "acme"
        assert normalize_company_name("Tech Corp") == "tech"
        assert normalize_company_name("My Company LLC") == "my"

    def test_normalize_company_name_special_chars(self):
        """Test normalization removes special characters."""
        assert normalize_company_name("Acme & Co.") == "acme"
        assert normalize_company_name("Tech@Home, Inc") == "techhome"

    def test_normalize_domain_basic(self):
        """Test basic domain normalization."""
        assert normalize_domain("https://example.com") == "example.com"
        assert normalize_domain("http://www.example.com") == "example.com"
        assert normalize_domain("example.com") == "example.com"

    def test_normalize_domain_with_path(self):
        """Test domain normalization removes path."""
        assert normalize_domain("https://example.com/about") == "example.com"
        assert normalize_domain("https://www.example.com/team") == "example.com"

    def test_normalize_domain_invalid(self):
        """Test domain normalization handles invalid input."""
        assert normalize_domain("") is None
        assert normalize_domain(None) is None


class TestCompanyRepository:
    """Test company repository operations."""

    def test_create_company(self, db: Session, test_user):
        """Test creating a company."""
        repo = CompanyRepository(db)
        company = repo.create(
            user_id=test_user.id,
            name="Test Company",
            normalized_name="test company",
            normalized_domain="testcompany.com",
            website="https://testcompany.com",
            description="A test company",
        )

        assert company.id is not None
        assert company.user_id == test_user.id
        assert company.name == "Test Company"
        assert company.normalized_name == "test company"

    def test_get_by_id(self, db: Session, test_user):
        """Test getting company by ID."""
        repo = CompanyRepository(db)
        company = repo.create(
            user_id=test_user.id,
            name="Test Company",
            normalized_name="test company",
        )

        found = repo.get_by_id(company.id, test_user.id)
        assert found is not None
        assert found.id == company.id

    def test_find_by_normalized_domain(self, db: Session, test_user):
        """Test finding company by normalized domain."""
        repo = CompanyRepository(db)
        company = repo.create(
            user_id=test_user.id,
            name="Test Company",
            normalized_name="test company",
            normalized_domain="testcompany.com",
        )

        found = repo.find_by_normalized_domain("testcompany.com", test_user.id)
        assert found is not None
        assert found.id == company.id

    def test_list_companies(self, db: Session, test_user):
        """Test listing companies with pagination."""
        repo = CompanyRepository(db)

        # Create multiple companies
        for i in range(5):
            repo.create(
                user_id=test_user.id,
                name=f"Company {i}",
                normalized_name=f"company {i}",
            )

        companies, total = repo.list_companies(test_user.id, skip=0, limit=10)
        assert len(companies) == 5
        assert total == 5

    def test_list_companies_with_search(self, db: Session, test_user):
        """Test listing companies with search filter."""
        repo = CompanyRepository(db)

        repo.create(
            user_id=test_user.id,
            name="Acme Corp",
            normalized_name="acme corp",
        )
        repo.create(
            user_id=test_user.id,
            name="Tech Solutions",
            normalized_name="tech solutions",
        )

        companies, total = repo.list_companies(test_user.id, search="Acme")
        assert len(companies) == 1
        assert companies[0].name == "Acme Corp"

    def test_user_isolation(self, db: Session, test_user, test_user_2):
        """Test that companies are isolated per user."""
        repo = CompanyRepository(db)

        # Create company for user 1
        company1 = repo.create(
            user_id=test_user.id,
            name="User 1 Company",
            normalized_name="user 1 company",
        )

        # Create company for user 2
        company2 = repo.create(
            user_id=test_user_2.id,
            name="User 2 Company",
            normalized_name="user 2 company",
        )

        # User 1 can only see their own company
        companies1, total1 = repo.list_companies(test_user.id)
        assert total1 == 1
        assert companies1[0].id == company1.id

        # User 2 can only see their own company
        companies2, total2 = repo.list_companies(test_user_2.id)
        assert total2 == 1
        assert companies2[0].id == company2.id


class TestCompanyAPI:
    """Test company API endpoints."""

    def test_list_companies_requires_auth(self, client: TestClient):
        """Test that listing companies requires authentication."""
        response = client.get("/api/v1/companies")
        # FastAPI returns 403 when no credentials are provided
        assert response.status_code == 403

    def test_create_company(self, client: TestClient, auth_headers):
        """Test creating a company via API."""
        response = client.post(
            "/api/v1/companies",
            json={
                "name": "New Company",
                "website": "https://newcompany.com",
                "description": "A new company",
            },
            headers=auth_headers,
        )

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Company"
        assert data["website"] == "https://newcompany.com"

    def test_list_companies(self, client: TestClient, auth_headers):
        """Test listing companies via API."""
        # Create some companies
        for i in range(3):
            client.post(
                "/api/v1/companies",
                json={"name": f"Company {i}"},
                headers=auth_headers,
            )

        response = client.get("/api/v1/companies", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 3
        assert len(data["items"]) >= 3

    def test_get_company_detail(self, client: TestClient, auth_headers):
        """Test getting company details via API."""
        # Create a company
        create_response = client.post(
            "/api/v1/companies",
            json={"name": "Detail Company"},
            headers=auth_headers,
        )
        company_id = create_response.json()["id"]

        # Get company details
        response = client.get(f"/api/v1/companies/{company_id}", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Detail Company"
        assert "sources" in data

    def test_update_company(self, client: TestClient, auth_headers):
        """Test updating a company via API."""
        # Create a company
        create_response = client.post(
            "/api/v1/companies",
            json={"name": "Original Name"},
            headers=auth_headers,
        )
        company_id = create_response.json()["id"]

        # Update the company
        response = client.patch(
            f"/api/v1/companies/{company_id}",
            json={"name": "Updated Name", "industry": "Technology"},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Updated Name"
        assert data["industry"] == "Technology"

    def test_delete_company(self, client: TestClient, auth_headers):
        """Test deleting a company via API."""
        # Create a company
        create_response = client.post(
            "/api/v1/companies",
            json={"name": "To Delete"},
            headers=auth_headers,
        )
        company_id = create_response.json()["id"]

        # Delete the company
        response = client.delete(f"/api/v1/companies/{company_id}", headers=auth_headers)
        assert response.status_code == 204

        # Verify it's deleted
        get_response = client.get(f"/api/v1/companies/{company_id}", headers=auth_headers)
        assert get_response.status_code == 404


class TestDiscoveryAPI:
    """Test discovery API endpoints."""

    def test_list_discovery_runs_requires_auth(self, client: TestClient):
        """Test that listing discovery runs requires authentication."""
        response = client.get("/api/v1/discovery/runs")
        # FastAPI returns 403 when no credentials are provided
        assert response.status_code == 403

    def test_list_discovery_runs_empty(self, client: TestClient, auth_headers):
        """Test listing discovery runs when empty."""
        response = client.get("/api/v1/discovery/runs", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert len(data["items"]) == 0

    @pytest.mark.skip(reason="Makes real API calls; run manually to test integration")
    @pytest.mark.asyncio
    async def test_execute_discovery_github(self, client: TestClient, auth_headers):
        """Test executing a GitHub discovery search."""
        response = client.post(
            "/api/v1/discovery/search",
            json={
                "provider": "github",
                "technologies": ["Python", "FastAPI"],
                "limit": 5,
            },
            headers=auth_headers,
        )

        # Should return 202 Accepted (async operation)
        assert response.status_code == 202
        data = response.json()
        assert data["provider"] == "github"
        assert data["status"] in ["pending", "running"]

    def test_execute_discovery_invalid_provider(self, client: TestClient, auth_headers):
        """Test executing discovery with invalid provider."""
        response = client.post(
            "/api/v1/discovery/search",
            json={
                "provider": "invalid",
                "limit": 10,
            },
            headers=auth_headers,
        )

        assert response.status_code == 422  # Validation error


class TestCompanyDeduplication:
    """Test company deduplication logic."""

    def test_duplicate_by_domain(self, db: Session, test_user):
        """Test that companies with same domain are detected."""
        repo = CompanyRepository(db)

        # Create first company
        company1 = repo.create(
            user_id=test_user.id,
            name="Company One",
            normalized_name="company one",
            normalized_domain="example.com",
        )

        # Try to find duplicate
        duplicate = repo.find_by_normalized_domain("example.com", test_user.id)
        assert duplicate is not None
        assert duplicate.id == company1.id

    def test_no_duplicate_different_users(self, db: Session, test_user, test_user_2):
        """Test that same domain for different users is allowed."""
        repo = CompanyRepository(db)

        # Create company for user 1
        company1 = repo.create(
            user_id=test_user.id,
            name="Company One",
            normalized_name="company one",
            normalized_domain="example.com",
        )

        # Create company for user 2 with same domain
        company2 = repo.create(
            user_id=test_user_2.id,
            name="Company Two",
            normalized_name="company two",
            normalized_domain="example.com",
        )

        assert company1.id != company2.id
        assert company1.normalized_domain == company2.normalized_domain
