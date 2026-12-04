"""Tests for email discovery and management."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.utils.email_validation import (
    normalize_email,
    validate_email_syntax,
    validate_domain_exists,
    check_mx_records,
    classify_email_type,
    extract_domain_from_email,
)
from app.services.email_verification import EmailVerificationService
from app.integrations.email import DiscoveredEmail, EmailDiscoveryParams
from app.repositories.email_repository import EmailRepository, EmailSourceRepository


class TestEmailNormalization:
    """Test email normalization."""

    def test_normalize_email(self):
        """Test email normalization."""
        assert normalize_email("Test@Example.COM") == "test@example.com"
        assert normalize_email("  user@domain.com  ") == "user@domain.com"
        assert normalize_email("USER@DOMAIN.COM") == "user@domain.com"


class TestEmailSyntaxValidation:
    """Test email syntax validation."""

    def test_valid_emails(self):
        """Test valid email formats."""
        valid_emails = [
            "user@example.com",
            "first.last@example.com",
            "user+tag@example.co.uk",
            "test123@test-domain.com",
        ]
        
        for email in valid_emails:
            is_valid, error = validate_email_syntax(email)
            assert is_valid, f"Email {email} should be valid, error: {error}"
            assert error is None

    def test_invalid_emails(self):
        """Test invalid email formats."""
        invalid_emails = [
            "",
            "not-an-email",
            "@example.com",
            "user@",
            "user@@example.com",
            "user@.com",
            "user..name@example.com",
            ".user@example.com",
            "user.@example.com",
            "a" * 255 + "@example.com",  # Too long
        ]
        
        for email in invalid_emails:
            is_valid, error = validate_email_syntax(email)
            assert not is_valid, f"Email {email} should be invalid"
            assert error is not None


class TestEmailDomainValidation:
    """Test email domain validation."""

    @patch('dns.resolver.Resolver.resolve')
    def test_domain_exists(self, mock_resolve):
        """Test domain existence check."""
        mock_resolve.return_value = True
        
        is_valid, error = validate_domain_exists("example.com")
        assert is_valid
        assert error is None

    @patch('dns.resolver.Resolver.resolve')
    def test_domain_not_exists(self, mock_resolve):
        """Test non-existent domain."""
        import dns.resolver
        mock_resolve.side_effect = dns.resolver.NXDOMAIN
        
        is_valid, error = validate_domain_exists("nonexistent-domain-12345.com")
        assert not is_valid
        assert "does not exist" in error.lower()

    @patch('dns.resolver.Resolver.resolve')
    def test_domain_timeout(self, mock_resolve):
        """Test DNS timeout handling."""
        import dns.exception
        mock_resolve.side_effect = dns.exception.Timeout
        
        is_valid, error = validate_domain_exists("example.com", timeout=1.0)
        assert not is_valid
        assert "timed out" in error.lower()


class TestMXRecords:
    """Test MX record checking."""

    @patch('dns.resolver.Resolver.resolve')
    def test_mx_records_exist(self, mock_resolve):
        """Test MX records check."""
        mock_mx = MagicMock()
        mock_mx.exchange = "mail.example.com."
        mock_resolve.return_value = [mock_mx]
        
        has_mx, error, mx_hosts = check_mx_records("example.com")
        assert has_mx
        assert error is None
        assert mx_hosts is not None
        assert len(mx_hosts) > 0

    @patch('dns.resolver.Resolver.resolve')
    def test_no_mx_records(self, mock_resolve):
        """Test domain without MX records."""
        import dns.resolver
        mock_resolve.side_effect = dns.resolver.NoAnswer
        
        has_mx, error, mx_hosts = check_mx_records("example.com")
        assert not has_mx
        assert "no mx record" in error.lower()
        assert mx_hosts is None


class TestEmailTypeClassification:
    """Test email type classification."""

    def test_business_email(self):
        """Test business email classification."""
        assert classify_email_type("john.doe@acme.com", "acme.com") == "business"
        assert classify_email_type("jane-smith@company.io", "company.io") == "business"

    def test_generic_business_email(self):
        """Test generic business email classification."""
        generic_emails = [
            ("info@company.com", "company.com"),
            ("contact@startup.io", "startup.io"),
            ("sales@business.com", "business.com"),
            ("support@tech.com", "tech.com"),
        ]
        
        for email, domain in generic_emails:
            assert classify_email_type(email, domain) == "generic_business"

    def test_personal_email(self):
        """Test personal email classification."""
        personal_emails = [
            ("user@gmail.com", "gmail.com"),
            ("person@yahoo.com", "yahoo.com"),
            ("someone@hotmail.com", "hotmail.com"),
        ]
        
        for email, domain in personal_emails:
            assert classify_email_type(email, domain) == "personal"

    def test_unknown_email(self):
        """Test unknown email classification."""
        assert classify_email_type("random123@domain.com", "domain.com") == "unknown"


class TestExtractDomain:
    """Test domain extraction."""

    def test_extract_domain(self):
        """Test domain extraction from email."""
        assert extract_domain_from_email("user@example.com") == "example.com"
        assert extract_domain_from_email("TEST@EXAMPLE.COM") == "example.com"
        assert extract_domain_from_email("user@sub.domain.com") == "sub.domain.com"

    def test_invalid_email(self):
        """Test domain extraction from invalid email."""
        assert extract_domain_from_email("not-an-email") is None
        assert extract_domain_from_email("@example.com") == "example.com"


class TestEmailVerificationService:
    """Test email verification service."""

    @patch('app.utils.email_validation.validate_domain_exists')
    @patch('app.utils.email_validation.check_mx_records')
    def test_verify_valid_email(self, mock_mx, mock_domain):
        """Test verification of valid email."""
        mock_domain.return_value = (True, None)
        mock_mx.return_value = (True, None, ["mail.example.com"])
        
        service = EmailVerificationService()
        result = service.verify_email("user@example.com", "official_website")
        
        assert result["verification_status"] in ["domain_valid", "publicly_published"]
        assert result["confidence_score"] > 0.5
        assert result["email_type"] == "unknown"

    def test_verify_invalid_syntax(self):
        """Test verification of email with invalid syntax."""
        service = EmailVerificationService()
        result = service.verify_email("not-an-email", "unknown")
        
        assert result["verification_status"] == "invalid"
        assert result["confidence_score"] == 0.0
        assert len(result["errors"]) > 0

    @patch('app.utils.email_validation.validate_domain_exists')
    @patch('app.utils.email_validation.check_mx_records')
    def test_verify_publicly_published(self, mock_mx, mock_domain):
        """Test verification upgrades status for official sources."""
        mock_domain.return_value = (True, None)
        mock_mx.return_value = (True, None, ["mail.example.com"])
        
        service = EmailVerificationService()
        result = service.verify_email("contact@company.com", "official_website")
        
        assert result["verification_status"] == "publicly_published"
        assert result["confidence_score"] >= 0.7


class TestEmailRepository:
    """Test email repository operations."""

    def test_create_email(self, db, test_user, test_company):
        """Test email creation."""
        repo = EmailRepository(db)
        
        email = repo.create(
            email="test@company.com",
            normalized_email="test@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
            email_type="business",
            verification_status="syntax_valid",
            confidence_score=0.7,
        )
        
        assert email.id is not None
        assert email.email == "test@company.com"
        assert email.user_id == test_user.id
        assert email.company_id == test_company.id

    def test_find_by_email(self, db, test_user, test_company):
        """Test finding email by address."""
        repo = EmailRepository(db)
        
        # Create email
        created = repo.create(
            email="find@company.com",
            normalized_email="find@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        # Find it
        found = repo.find_by_email("find@company.com", test_user.id)
        
        assert found is not None
        assert found.id == created.id
        assert found.email == "find@company.com"

    def test_user_isolation(self, db, test_user, test_user_2, test_company):
        """Test that emails are isolated by user."""
        repo = EmailRepository(db)
        
        # Create email for user 1
        email1 = repo.create(
            email="isolated@company.com",
            normalized_email="isolated@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        # Try to find with user 2
        found = repo.find_by_email("isolated@company.com", test_user_2.id)
        
        assert found is None

    def test_find_by_company(self, db, test_user, test_company):
        """Test finding emails by company."""
        repo = EmailRepository(db)
        
        # Create multiple emails
        for i in range(3):
            repo.create(
                email=f"email{i}@company.com",
                normalized_email=f"email{i}@company.com",
                user_id=test_user.id,
                company_id=test_company.id,
            )
        
        # Find all
        emails = repo.find_by_company(test_company.id, test_user.id)
        
        assert len(emails) == 3

    def test_list_with_filters(self, db, test_user, test_company):
        """Test listing emails with filters."""
        repo = EmailRepository(db)
        
        # Create emails with different statuses
        repo.create(
            email="verified@company.com",
            normalized_email="verified@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
            verification_status="domain_valid",
            email_type="business",
        )
        
        repo.create(
            email="unverified@company.com",
            normalized_email="unverified@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
            verification_status="unverified",
            email_type="generic_business",
        )
        
        # Filter by verification status
        verified_emails, total = repo.list_emails(
            user_id=test_user.id,
            verification_status="domain_valid",
        )
        
        assert total == 1
        assert verified_emails[0].verification_status == "domain_valid"
        
        # Filter by email type
        business_emails, total = repo.list_emails(
            user_id=test_user.id,
            email_type="business",
        )
        
        assert total == 1
        assert business_emails[0].email_type == "business"

    def test_duplicate_email_prevention(self, db, test_user, test_company):
        """Test that duplicate emails are prevented."""
        repo = EmailRepository(db)
        
        # Create first email
        repo.create(
            email="duplicate@company.com",
            normalized_email="duplicate@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        # Try to create duplicate
        with pytest.raises(Exception):  # Should raise integrity error
            repo.create(
                email="duplicate@company.com",
                normalized_email="duplicate@company.com",
                user_id=test_user.id,
                company_id=test_company.id,
            )


class TestEmailSourceRepository:
    """Test email source repository."""

    def test_create_source(self, db, test_user, test_company):
        """Test creating email source."""
        email_repo = EmailRepository(db)
        source_repo = EmailSourceRepository(db)
        
        # Create email
        email = email_repo.create(
            email="sourced@company.com",
            normalized_email="sourced@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        # Create source
        source = source_repo.create(
            email_address_id=email.id,
            source_type="official_website",
            source_url="https://company.com/contact",
            source_title="Contact Page",
            evidence_text="Found on official contact page",
            confidence_score=0.9,
        )
        
        assert source.id is not None
        assert source.email_address_id == email.id
        assert source.source_type == "official_website"

    def test_get_sources_by_email(self, db, test_user, test_company):
        """Test getting sources for an email."""
        email_repo = EmailRepository(db)
        source_repo = EmailSourceRepository(db)
        
        # Create email
        email = email_repo.create(
            email="multi-source@company.com",
            normalized_email="multi-source@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        # Create multiple sources
        for i in range(3):
            source_repo.create(
                email_address_id=email.id,
                source_type=f"source_{i}",
                source_url=f"https://company.com/page{i}",
                confidence_score=0.8,
            )
        
        # Get all sources
        sources = source_repo.get_by_email(email.id)
        
        assert len(sources) == 3


class TestEmailDiscoveryAPI:
    """Test email discovery API endpoints."""

    @pytest.mark.asyncio
    @patch('app.integrations.email.website_provider.WebsiteEmailProvider.discover_emails')
    @patch('app.utils.email_validation.validate_domain_exists')
    @patch('app.utils.email_validation.check_mx_records')
    async def test_discover_company_emails(
        self, mock_mx, mock_domain, mock_discover, client, auth_headers, test_company
    ):
        """Test company email discovery endpoint."""
        mock_domain.return_value = (True, None)
        mock_mx.return_value = (True, None, ["mail.company.com"])
        
        # Mock discovered emails
        mock_discover.return_value = [
            DiscoveredEmail(
                email="contact@company.com",
                source_type="official_website",
                source_url="https://company.com/contact",
                source_title="Contact Page",
                confidence_score=0.8,
            )
        ]
        
        response = client.post(
            f"/api/v1/emails/research/company/{test_company.id}",
            json={"max_emails": 10},
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["emails_discovered"] >= 0
        assert "emails" in data

    def test_discover_company_emails_not_found(self, client, auth_headers):
        """Test email discovery for non-existent company."""
        import uuid
        fake_id = uuid.uuid4()
        
        response = client.post(
            f"/api/v1/emails/research/company/{fake_id}",
            json={"max_emails": 10},
            headers=auth_headers,
        )
        
        assert response.status_code == 404

    def test_list_emails(self, client, auth_headers, db, test_user, test_company):
        """Test listing emails."""
        # Create some test emails
        repo = EmailRepository(db)
        for i in range(3):
            repo.create(
                email=f"list{i}@company.com",
                normalized_email=f"list{i}@company.com",
                user_id=test_user.id,
                company_id=test_company.id,
            )
        
        response = client.get(
            "/api/v1/emails",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "emails" in data
        assert "total" in data
        assert data["total"] >= 3

    def test_get_email_by_id(self, client, auth_headers, db, test_user, test_company):
        """Test getting email by ID."""
        repo = EmailRepository(db)
        email = repo.create(
            email="get@company.com",
            normalized_email="get@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        response = client.get(
            f"/api/v1/emails/{email.id}",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "get@company.com"

    def test_update_email(self, client, auth_headers, db, test_user, test_company):
        """Test updating email."""
        repo = EmailRepository(db)
        email = repo.create(
            email="update@company.com",
            normalized_email="update@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
            is_primary=False,
        )
        
        response = client.patch(
            f"/api/v1/emails/{email.id}",
            json={"is_primary": True},
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["is_primary"] is True

    def test_delete_email(self, client, auth_headers, db, test_user, test_company):
        """Test deleting email."""
        repo = EmailRepository(db)
        email = repo.create(
            email="delete@company.com",
            normalized_email="delete@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
        )
        
        response = client.delete(
            f"/api/v1/emails/{email.id}",
            headers=auth_headers,
        )
        
        assert response.status_code == 204
        
        # Verify it's deleted
        found = repo.find_by_email("delete@company.com", test_user.id)
        assert found is None

    def test_filter_by_verification_status(self, client, auth_headers, db, test_user, test_company):
        """Test filtering emails by verification status."""
        repo = EmailRepository(db)
        repo.create(
            email="verified@company.com",
            normalized_email="verified@company.com",
            user_id=test_user.id,
            company_id=test_company.id,
            verification_status="domain_valid",
        )
        
        response = client.get(
            "/api/v1/emails?verification_status=domain_valid",
            headers=auth_headers,
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert all(e["verification_status"] == "domain_valid" for e in data["emails"])
