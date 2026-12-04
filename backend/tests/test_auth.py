"""Tests for authentication endpoints."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.repositories.user_repository import UserRepository


class TestRegistration:
    """Tests for user registration."""

    def test_register_success(self, client: TestClient, test_user_data):
        """Test successful user registration."""
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 201
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
        assert "id" in data
        assert data["is_active"] is True
        assert data["is_verified"] is False
        assert "hashed_password" not in data
        assert "password" not in data

    def test_register_duplicate_email(self, client: TestClient, test_user_data):
        """Test registration with duplicate email."""
        # Register first user
        response1 = client.post("/api/v1/auth/register", json=test_user_data)
        assert response1.status_code == 201
        
        # Try to register with same email
        response2 = client.post("/api/v1/auth/register", json=test_user_data)
        assert response2.status_code == 400
        assert "detail" in response2.json()

    def test_register_invalid_email(self, client: TestClient, test_user_data):
        """Test registration with invalid email."""
        test_user_data["email"] = "invalid-email"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    def test_register_weak_password_no_uppercase(self, client: TestClient, test_user_data):
        """Test registration with password missing uppercase."""
        test_user_data["password"] = "testpass123!@#"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    def test_register_weak_password_no_lowercase(self, client: TestClient, test_user_data):
        """Test registration with password missing lowercase."""
        test_user_data["password"] = "TESTPASS123!@#"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422

    def test_register_weak_password_no_digit(self, client: TestClient, test_user_data):
        """Test registration with password missing digit."""
        test_user_data["password"] = "TestPass!@#"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422

    def test_register_weak_password_no_special(self, client: TestClient, test_user_data):
        """Test registration with password missing special character."""
        test_user_data["password"] = "TestPass123"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422

    def test_register_weak_password_too_short(self, client: TestClient, test_user_data):
        """Test registration with password too short."""
        test_user_data["password"] = "Tp1!2"
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422

    def test_register_empty_full_name(self, client: TestClient, test_user_data):
        """Test registration with empty full name."""
        test_user_data["full_name"] = "   "
        response = client.post("/api/v1/auth/register", json=test_user_data)
        
        assert response.status_code == 422


class TestLogin:
    """Tests for user login."""

    def test_login_success(self, client: TestClient, test_user_data, test_user_login_data):
        """Test successful login."""
        # Register user first
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # Login
        response = client.post("/api/v1/auth/login", json=test_user_login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert len(data["access_token"]) > 0
        assert len(data["refresh_token"]) == 64  # hex token is 64 chars

    def test_login_incorrect_password(self, client: TestClient, test_user_data, test_user_login_data):
        """Test login with incorrect password."""
        # Register user first
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # Login with wrong password
        test_user_login_data["password"] = "WrongPass123!@#"
        response = client.post("/api/v1/auth/login", json=test_user_login_data)
        
        assert response.status_code == 401
        assert "detail" in response.json()

    def test_login_nonexistent_user(self, client: TestClient):
        """Test login with non-existent user."""
        response = client.post("/api/v1/auth/login", json={
            "email": "nonexistent@example.com",
            "password": "TestPass123!@#"
        })
        
        assert response.status_code == 401
        assert "detail" in response.json()

    def test_login_inactive_user(self, client: TestClient, db: Session, test_user_data, test_user_login_data):
        """Test login with inactive user."""
        # Register user first
        client.post("/api/v1/auth/register", json=test_user_data)
        
        # Deactivate user
        user_repo = UserRepository(db)
        user = user_repo.get_by_email(test_user_data["email"])
        user.is_active = False
        user_repo.update(user)
        
        # Try to login
        response = client.post("/api/v1/auth/login", json=test_user_login_data)
        
        assert response.status_code == 403
        assert "detail" in response.json()


class TestRefreshToken:
    """Tests for refresh token."""

    def test_refresh_token_success(self, client: TestClient, test_user_data, test_user_login_data):
        """Test successful token refresh."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        refresh_token = login_response.json()["refresh_token"]
        
        # Refresh token
        response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        # New refresh token should be different (rotation)
        assert data["refresh_token"] != refresh_token

    def test_refresh_token_reuse_prevention(self, client: TestClient, test_user_data, test_user_login_data):
        """Test that refresh tokens cannot be reused."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        refresh_token = login_response.json()["refresh_token"]
        
        # Refresh token once
        response1 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert response1.status_code == 200
        
        # Try to reuse the same token
        response2 = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert response2.status_code == 401

    def test_refresh_invalid_token(self, client: TestClient):
        """Test refresh with invalid token."""
        response = client.post("/api/v1/auth/refresh", json={"refresh_token": "invalid_token"})
        
        assert response.status_code == 401
        assert "detail" in response.json()


class TestLogout:
    """Tests for logout."""

    def test_logout_success(self, client: TestClient, test_user_data, test_user_login_data):
        """Test successful logout."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        refresh_token = login_response.json()["refresh_token"]
        
        # Logout
        response = client.post("/api/v1/auth/logout", json={"refresh_token": refresh_token})
        
        assert response.status_code == 204
        
        # Try to use the revoked token
        refresh_response = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_token})
        assert refresh_response.status_code == 401


class TestProtectedEndpoint:
    """Tests for protected endpoints."""

    def test_get_current_user_success(self, client: TestClient, test_user_data, test_user_login_data):
        """Test getting current user with valid token."""
        # Register and login
        client.post("/api/v1/auth/register", json=test_user_data)
        login_response = client.post("/api/v1/auth/login", json=test_user_login_data)
        access_token = login_response.json()["access_token"]
        
        # Get current user
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["full_name"] == test_user_data["full_name"]
        assert "hashed_password" not in data

    def test_get_current_user_no_token(self, client: TestClient):
        """Test getting current user without token."""
        response = client.get("/api/v1/auth/me")
        
        # FastAPI returns 403 when no credentials are provided
        assert response.status_code == 403

    def test_get_current_user_invalid_token(self, client: TestClient):
        """Test getting current user with invalid token."""
        response = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer invalid_token"}
        )
        
        assert response.status_code == 401


class TestUserIsolation:
    """Tests for user isolation."""

    def test_users_isolated(self, client: TestClient):
        """Test that users are properly isolated."""
        # Register two users
        user1_data = {
            "email": "user1@example.com",
            "full_name": "User One",
            "password": "TestPass123!@#"
        }
        user2_data = {
            "email": "user2@example.com",
            "full_name": "User Two",
            "password": "TestPass123!@#"
        }
        
        client.post("/api/v1/auth/register", json=user1_data)
        client.post("/api/v1/auth/register", json=user2_data)
        
        # Login as user1
        login1 = client.post("/api/v1/auth/login", json={
            "email": user1_data["email"],
            "password": user1_data["password"]
        })
        token1 = login1.json()["access_token"]
        
        # Login as user2
        login2 = client.post("/api/v1/auth/login", json={
            "email": user2_data["email"],
            "password": user2_data["password"]
        })
        token2 = login2.json()["access_token"]
        
        # Get user1 info with user1 token
        response1 = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token1}"}
        )
        assert response1.json()["email"] == user1_data["email"]
        
        # Get user2 info with user2 token
        response2 = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token2}"}
        )
        assert response2.json()["email"] == user2_data["email"]
