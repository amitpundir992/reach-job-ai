"""Additional security tests for authentication."""

import pytest
from datetime import datetime, timedelta, timezone
import uuid

from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    verify_token,
    create_refresh_token,
    hash_token,
)


class TestPasswordHashing:
    """Tests for Argon2id password hashing."""

    def test_hash_password_argon2id(self):
        """Test that passwords are hashed using Argon2id."""
        password = "TestPass123!@#"
        hashed = get_password_hash(password)
        
        # Argon2 hashes start with $argon2
        assert hashed.startswith("$argon2")
        assert len(hashed) > 50
        assert password not in hashed

    def test_verify_correct_password(self):
        """Test password verification with correct password."""
        password = "TestPass123!@#"
        hashed = get_password_hash(password)
        
        assert verify_password(password, hashed) is True

    def test_verify_incorrect_password(self):
        """Test password verification with incorrect password."""
        password = "TestPass123!@#"
        wrong_password = "WrongPass123!@#"
        hashed = get_password_hash(password)
        
        assert verify_password(wrong_password, hashed) is False

    def test_different_hashes_for_same_password(self):
        """Test that same password produces different hashes (salt)."""
        password = "TestPass123!@#"
        hash1 = get_password_hash(password)
        hash2 = get_password_hash(password)
        
        assert hash1 != hash2
        assert verify_password(password, hash1) is True
        assert verify_password(password, hash2) is True


class TestJWTTokens:
    """Tests for JWT token creation and verification."""

    def test_create_access_token(self):
        """Test access token creation."""
        data = {"sub": str(uuid.uuid4()), "email": "test@example.com"}
        token = create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 50
        
        # Verify token
        payload = verify_token(token)
        assert payload is not None
        assert payload["sub"] == data["sub"]
        assert payload["email"] == data["email"]
        assert payload["type"] == "access"
        assert "exp" in payload

    def test_access_token_expiration(self):
        """Test that access token includes expiration."""
        data = {"sub": str(uuid.uuid4())}
        expires_delta = timedelta(minutes=5)
        token = create_access_token(data, expires_delta)
        
        payload = verify_token(token)
        assert payload is not None
        
        # Check expiration is set
        exp = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
        now = datetime.now(timezone.utc)
        
        # Should expire in approximately 5 minutes
        time_until_expiry = exp - now
        assert timedelta(minutes=4) < time_until_expiry < timedelta(minutes=6)

    def test_verify_invalid_token(self):
        """Test verification of invalid token."""
        invalid_token = "invalid.jwt.token"
        payload = verify_token(invalid_token)
        
        assert payload is None

    def test_verify_malformed_token(self):
        """Test verification of malformed token."""
        malformed_token = "not_a_jwt_at_all"
        payload = verify_token(malformed_token)
        
        assert payload is None


class TestRefreshTokens:
    """Tests for refresh token generation and hashing."""

    def test_create_refresh_token(self):
        """Test refresh token creation."""
        token = create_refresh_token()
        
        assert isinstance(token, str)
        assert len(token) == 64  # 32 bytes hex = 64 characters
        assert all(c in "0123456789abcdef" for c in token)

    def test_different_refresh_tokens(self):
        """Test that each refresh token is unique."""
        token1 = create_refresh_token()
        token2 = create_refresh_token()
        
        assert token1 != token2

    def test_hash_token(self):
        """Test token hashing for storage."""
        token = create_refresh_token()
        hashed = hash_token(token)
        
        assert isinstance(hashed, str)
        assert len(hashed) == 64  # SHA-256 hex = 64 characters
        assert hashed != token
        
        # Same token should produce same hash
        hashed2 = hash_token(token)
        assert hashed == hashed2

    def test_hash_different_tokens(self):
        """Test that different tokens produce different hashes."""
        token1 = create_refresh_token()
        token2 = create_refresh_token()
        
        hash1 = hash_token(token1)
        hash2 = hash_token(token2)
        
        assert hash1 != hash2


class TestSecurityProperties:
    """Tests for security properties and best practices."""

    def test_password_not_in_response(self, client, test_user_data):
        """Test that password is never in API responses."""
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        
        # Check no password fields in response
        assert "password" not in data
        assert "hashed_password" not in data
        assert test_user_data["password"] not in str(data)

    def test_hashed_password_not_in_response(self, client, test_user_data, test_user_login_data):
        """Test that hashed password is never exposed."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        access_token = login_response.json()["access_token"]
        
        # Get user info
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert "password" not in data
        assert "hashed_password" not in data

    def test_token_revocation_isolation(self, client, test_user_data, test_user_login_data):
        """Test that revoking one token doesn't affect other sessions."""
        # Register user
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # Create two login sessions
        login1 = client.post("/api/v1/auth/login", json=test_user_login_data)
        login2 = client.post("/api/v1/auth/login", json=test_user_login_data)
        
        refresh_token1 = login1.json()["refresh_token"]
        refresh_token2 = login2.json()["refresh_token"]
        
        # Revoke first token
        client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token1})
        
        # First token should be invalid
        response1 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token1})
        assert response1.status_code == 401
        
        # Second token should still work
        response2 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token2})
        assert response2.status_code == 200

    def test_concurrent_refresh_prevention(self, client, test_user_data, test_user_login_data):
        """Test that concurrent refresh attempts don't create multiple valid tokens."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        refresh_token = login_response.json()["refresh_token"]
        
        # First refresh should succeed
        response1 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert response1.status_code == 200
        new_refresh_token = response1.json()["refresh_token"]
        
        # Second refresh with old token should fail (token rotation)
        response2 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert response2.status_code == 401
        
        # New token should work
        response3 = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh_token})
        assert response3.status_code == 200
