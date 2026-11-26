"""Pytest configuration and fixtures."""

import pytest
from typing import Generator
from datetime import datetime, timezone
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.types import TypeDecorator, DateTime
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import get_db
from app.main import app as fastapi_app
from app.core.config import settings


# Custom TypeDecorator to handle timezone-aware datetimes in SQLite
class TZDateTime(TypeDecorator):
    impl = DateTime
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is not None:
            if value.tzinfo is not None:
                value = value.astimezone(timezone.utc).replace(tzinfo=None)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            value = value.replace(tzinfo=timezone.utc)
        return value


# Monkey patch DateTime to use TZDateTime for testing
import app.models.user
for attr_name in dir(app.models.user):
    attr = getattr(app.models.user, attr_name)
    if hasattr(attr, "__tablename__"):
        # It's a model class
        for column in attr.__table__.columns:
            if isinstance(column.type, DateTime):
                column.type = TZDateTime()


# Use in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

# Create engine with special settings for SQLite
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

# Enable foreign key constraints in SQLite
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def db() -> Generator[Session, None, None]:
    """
    Create a fresh database for each test.
    
    Yields:
        Database session
    """
    # Create all tables
    Base.metadata.create_all(bind=engine)
    
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        # Drop all tables after test
        Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def client(db: Session) -> Generator[TestClient, None, None]:
    """
    Create a test client with database override.
    
    Args:
        db: Database session
        
    Yields:
        Test client
    """
    def override_get_db():
        try:
            yield db
        finally:
            pass
    
    fastapi_app.dependency_overrides[get_db] = override_get_db
    
    with TestClient(fastapi_app) as test_client:
        yield test_client
    
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def test_user_data():
    """Test user registration data."""
    return {
        "email": "test@example.com",
        "full_name": "Test User",
        "password": "TestPass123!@#"
    }


@pytest.fixture
def test_user_login_data():
    """Test user login data."""
    return {
        "email": "test@example.com",
        "password": "TestPass123!@#"
    }


@pytest.fixture
def test_user(client: TestClient, test_user_data):
    """Create and return a test user."""
    from app.models.user import User
    from app.core.security import get_password_hash
    from app.db.session import get_db
    
    # Get DB from client
    db = next(fastapi_app.dependency_overrides[get_db]())
    
    # Create user directly in database
    user = User(
        email=test_user_data["email"],
        full_name=test_user_data["full_name"],
        hashed_password=get_password_hash(test_user_data["password"]),
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@pytest.fixture
def test_user_2(client: TestClient):
    """Create and return a second test user."""
    from app.models.user import User
    from app.core.security import get_password_hash
    from app.db.session import get_db
    
    # Get DB from client
    db = next(fastapi_app.dependency_overrides[get_db]())
    
    # Create user directly in database
    user = User(
        email="test2@example.com",
        full_name="Test User 2",
        hashed_password=get_password_hash("TestPass123!@#"),
        is_active=True,
        is_verified=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    return user


@pytest.fixture
def auth_headers(client: TestClient, test_user_data, test_user_login_data):
    """Get authentication headers for test user."""
    # Register user
    client.post("/api/v1/auth/register", json=test_user_data)
    
    # Login using JSON (not form data)
    response = client.post("/api/v1/auth/login", json=test_user_login_data)
    
    if response.status_code != 200:
        raise Exception(f"Login failed: {response.status_code} - {response.text}")
    
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def test_company(db: Session, test_user):
    """Create and return a test company."""
    from app.models.company import Company
    from app.utils.normalization import normalize_company_name, normalize_domain
    
    company = Company(
        user_id=test_user.id,
        name="Test Company Inc.",
        normalized_name=normalize_company_name("Test Company Inc."),
        website="https://testcompany.com",
        normalized_domain=normalize_domain("https://testcompany.com"),
        description="A test company",
        industry="Technology",
        is_active=True,
    )
    db.add(company)
    db.commit()
    db.refresh(company)
    
    return company
