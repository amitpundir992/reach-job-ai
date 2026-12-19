"""Tests for resume analysis functionality."""

import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.integrations.ai.base import (
    AIGenerationResult,
    AIProviderError,
    AIQuotaError,
    AITimeoutError,
    AIValidationError,
)
from app.models.resume import Resume
from app.models.resume_analysis import ResumeAnalysis
from app.models.user import User
from app.repositories.resume_analysis_repository import ResumeAnalysisRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.resume_analysis_service import ResumeAnalysisService


# ============================================================================
# Test Data
# ============================================================================


@pytest.fixture
def sample_resume_text():
    """Sample resume text for testing."""
    return """
John Doe
Senior Software Engineer
john.doe@example.com | +1-555-0123

PROFESSIONAL SUMMARY
Experienced software engineer with 5+ years in full-stack development.

SKILLS
Programming Languages: Python, JavaScript, TypeScript, Java
Frameworks: React, Django, FastAPI, Spring Boot
Databases: PostgreSQL, MongoDB, Redis
Cloud: AWS (EC2, S3, Lambda), Docker, Kubernetes
Tools: Git, Jenkins, JIRA

EXPERIENCE

Senior Software Engineer | Tech Corp Inc.
January 2022 - Present
- Led development of microservices architecture serving 1M+ users
- Implemented CI/CD pipelines reducing deployment time by 60%
- Mentored team of 5 junior developers

Software Engineer | StartupCo
June 2019 - December 2021
- Developed REST APIs using Django and PostgreSQL
- Built responsive frontend with React and TypeScript
- Integrated payment processing with Stripe

PROJECTS

E-Commerce Platform
Built a full-stack e-commerce platform with React, Node.js, and PostgreSQL.
Technologies: React, Node.js, Express, PostgreSQL, Stripe
Successfully processed over $100K in transactions within first 6 months.

Real-Time Chat Application
Developed real-time messaging system with WebSocket support.
Technologies: Python, FastAPI, WebSocket, Redis
Achieved sub-100ms message latency.

EDUCATION

Bachelor of Science in Computer Science
State University
Graduated: 2019
"""


@pytest.fixture
def mock_ai_response():
    """Mock AI provider response."""
    return {
        "full_name": "John Doe",
        "professional_headline": "Senior Software Engineer",
        "professional_summary": "Experienced software engineer with 5+ years in full-stack development.",
        "skills": {
            "languages": ["Python", "JavaScript", "TypeScript", "Java"],
            "frameworks": ["React", "Django", "FastAPI", "Spring Boot"],
            "databases": ["PostgreSQL", "MongoDB", "Redis"],
            "tools": ["Git", "Jenkins", "JIRA"],
            "cloud": ["AWS", "Docker", "Kubernetes"],
            "other": [],
        },
        "experience": [
            {
                "title": "Senior Software Engineer",
                "company": "Tech Corp Inc.",
                "duration": "January 2022 - Present",
                "responsibilities": [
                    "Led development of microservices architecture serving 1M+ users",
                    "Implemented CI/CD pipelines reducing deployment time by 60%",
                    "Mentored team of 5 junior developers",
                ],
            },
            {
                "title": "Software Engineer",
                "company": "StartupCo",
                "duration": "June 2019 - December 2021",
                "responsibilities": [
                    "Developed REST APIs using Django and PostgreSQL",
                    "Built responsive frontend with React and TypeScript",
                    "Integrated payment processing with Stripe",
                ],
            },
        ],
        "projects": [
            {
                "name": "E-Commerce Platform",
                "description": "Built a full-stack e-commerce platform with React, Node.js, and PostgreSQL.",
                "technologies": ["React", "Node.js", "Express", "PostgreSQL", "Stripe"],
                "outcomes": "Successfully processed over $100K in transactions within first 6 months.",
            },
            {
                "name": "Real-Time Chat Application",
                "description": "Developed real-time messaging system with WebSocket support.",
                "technologies": ["Python", "FastAPI", "WebSocket", "Redis"],
                "outcomes": "Achieved sub-100ms message latency.",
            },
        ],
        "education": [
            {
                "degree": "Bachelor of Science in Computer Science",
                "institution": "State University",
                "year": "2019",
            },
        ],
    }


@pytest.fixture
def test_resume(db: Session, test_user: User, sample_resume_text):
    """Create a test resume with extracted text."""
    repo = ResumeRepository(db)
    resume = repo.create(
        user_id=test_user.id,
        original_filename="test_resume.pdf",
        storage_key=f"resumes/{test_user.id}/test-resume",
        file_size=1024,
        file_type="pdf",
        extracted_text=sample_resume_text,
        parsing_status="success",
    )
    return resume


# ============================================================================
# Repository Tests
# ============================================================================


def test_create_resume_analysis(db: Session, test_resume: Resume, test_user: User):
    """Test creating a resume analysis record."""
    repo = ResumeAnalysisRepository(db)
    
    analysis = repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="John Doe",
        professional_headline="Software Engineer",
        analysis_status="completed",
    )
    
    assert analysis.id is not None
    assert analysis.resume_id == test_resume.id
    assert analysis.user_id == test_user.id
    assert analysis.full_name == "John Doe"
    assert analysis.analysis_status == "completed"


def test_get_analysis_by_resume_id(db: Session, test_resume: Resume, test_user: User):
    """Test retrieving analysis by resume ID."""
    repo = ResumeAnalysisRepository(db)
    
    # Create analysis
    created = repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        analysis_status="pending",
    )
    
    # Retrieve analysis
    retrieved = repo.get_by_resume_id(test_resume.id, test_user.id)
    
    assert retrieved is not None
    assert retrieved.id == created.id
    assert retrieved.resume_id == test_resume.id


def test_get_analysis_wrong_user(db: Session, test_resume: Resume, test_user: User, test_user_2: User):
    """Test that user cannot access another user's analysis."""
    repo = ResumeAnalysisRepository(db)
    
    # Create analysis for user 1
    repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        analysis_status="completed",
    )
    
    # Try to retrieve with user 2
    retrieved = repo.get_by_resume_id(test_resume.id, test_user_2.id)
    
    assert retrieved is None


def test_update_analysis(db: Session, test_resume: Resume, test_user: User):
    """Test updating analysis fields."""
    repo = ResumeAnalysisRepository(db)
    
    # Create analysis
    analysis = repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        analysis_status="pending",
    )
    
    # Update analysis
    updated = repo.update(
        analysis,
        full_name="Jane Smith",
        analysis_status="completed",
        analyzed_at=datetime.now(timezone.utc),
    )
    
    assert updated.full_name == "Jane Smith"
    assert updated.analysis_status == "completed"
    assert updated.analyzed_at is not None


# ============================================================================
# Service Tests with Mocked AI Provider
# ============================================================================


@pytest.mark.asyncio
async def test_analyze_resume_success(db: Session, test_resume: Resume, test_user: User, mock_ai_response):
    """Test successful resume analysis."""
    service = ResumeAnalysisService(db)
    
    # Mock AI provider
    mock_result = AIGenerationResult(
        content=mock_ai_response,
        model="gemini-1.5-flash",
        provider="gemini",
        tokens_used=1500,
    )
    
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_result
        
        # Analyze resume
        result = await service.analyze_resume(test_resume.id, test_user.id)
        
        # Verify result
        assert result.resume_id == str(test_resume.id)
        assert result.full_name == "John Doe"
        assert result.professional_headline == "Senior Software Engineer"
        assert result.analysis_status == "completed"
        assert result.analyzed_at is not None
        assert len(result.skills.languages) == 4
        assert len(result.experience) == 2
        assert len(result.projects) == 2
        assert len(result.education) == 1
        
        # Verify AI was called
        mock_generate.assert_called_once()


@pytest.mark.asyncio
async def test_analyze_resume_returns_existing(db: Session, test_resume: Resume, test_user: User, mock_ai_response):
    """Test that existing completed analysis is returned without calling AI."""
    service = ResumeAnalysisService(db)
    
    # Create existing completed analysis
    repo = ResumeAnalysisRepository(db)
    existing = repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Existing Name",
        analysis_status="completed",
        analyzed_at=datetime.now(timezone.utc),
    )
    
    # Mock AI provider (should not be called)
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        # Analyze resume
        result = await service.analyze_resume(test_resume.id, test_user.id)
        
        # Verify existing result is returned
        assert result.id == str(existing.id)
        assert result.full_name == "Existing Name"
        assert result.analysis_status == "completed"
        
        # Verify AI was NOT called
        mock_generate.assert_not_called()


@pytest.mark.asyncio
async def test_analyze_resume_force_reanalyze(db: Session, test_resume: Resume, test_user: User, mock_ai_response):
    """Test force reanalysis even with existing completed analysis."""
    service = ResumeAnalysisService(db)
    
    # Create existing completed analysis
    repo = ResumeAnalysisRepository(db)
    repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Old Name",
        analysis_status="completed",
        analyzed_at=datetime.now(timezone.utc),
    )
    
    # Mock AI provider
    mock_result = AIGenerationResult(
        content=mock_ai_response,
        model="gemini-1.5-flash",
        provider="gemini",
        tokens_used=1500,
    )
    
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_result
        
        # Force reanalyze
        result = await service.analyze_resume(test_resume.id, test_user.id, force_reanalyze=True)
        
        # Verify new result
        assert result.full_name == "John Doe"  # From mock_ai_response
        assert result.analysis_status == "completed"
        
        # Verify AI was called
        mock_generate.assert_called_once()


@pytest.mark.asyncio
async def test_analyze_resume_not_found(db: Session, test_user: User):
    """Test analyzing non-existent resume."""
    service = ResumeAnalysisService(db)
    
    fake_id = uuid.uuid4()
    
    with pytest.raises(Exception) as exc_info:
        await service.analyze_resume(fake_id, test_user.id)
    
    assert "not found" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_analyze_resume_parsing_failed(db: Session, test_user: User):
    """Test analyzing resume with failed parsing."""
    repo = ResumeRepository(db)
    resume = repo.create(
        user_id=test_user.id,
        original_filename="failed.pdf",
        storage_key=f"resumes/{test_user.id}/failed",
        file_size=1024,
        file_type="pdf",
        extracted_text=None,
        parsing_status="failed",
        parsing_error="Could not extract text",
    )
    
    service = ResumeAnalysisService(db)
    
    with pytest.raises(Exception) as exc_info:
        await service.analyze_resume(resume.id, test_user.id)
    
    assert "parsing error" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_analyze_resume_empty_text(db: Session, test_user: User):
    """Test analyzing resume with empty extracted text."""
    repo = ResumeRepository(db)
    resume = repo.create(
        user_id=test_user.id,
        original_filename="empty.pdf",
        storage_key=f"resumes/{test_user.id}/empty",
        file_size=1024,
        file_type="pdf",
        extracted_text="   ",  # Only whitespace
        parsing_status="success",
    )
    
    service = ResumeAnalysisService(db)
    
    with pytest.raises(Exception) as exc_info:
        await service.analyze_resume(resume.id, test_user.id)
    
    assert "no extracted text" in str(exc_info.value).lower()


@pytest.mark.asyncio
async def test_analyze_resume_timeout(db: Session, test_resume: Resume, test_user: User):
    """Test AI timeout during analysis."""
    service = ResumeAnalysisService(db)
    
    # Mock AI provider to raise timeout
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = AITimeoutError("Request timed out")
        
        with pytest.raises(HTTPException) as exc_info:
            await service.analyze_resume(test_resume.id, test_user.id)
        
        assert exc_info.value.status_code == 504
        
        # Verify analysis was marked as failed
        repo = ResumeAnalysisRepository(db)
        analysis = repo.get_by_resume_id(test_resume.id, test_user.id)
        assert analysis.analysis_status == "failed"
        assert "timed out" in analysis.analysis_error.lower()


@pytest.mark.asyncio
async def test_analyze_resume_quota_exceeded(db: Session, test_resume: Resume, test_user: User):
    """Test AI quota exceeded during analysis."""
    service = ResumeAnalysisService(db)
    
    # Mock AI provider to raise quota error
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = AIQuotaError("API quota exceeded")
        
        with pytest.raises(Exception) as exc_info:
            await service.analyze_resume(test_resume.id, test_user.id)
        
        assert exc_info.value.status_code == 429
        
        # Verify analysis was marked as failed
        repo = ResumeAnalysisRepository(db)
        analysis = repo.get_by_resume_id(test_resume.id, test_user.id)
        assert analysis.analysis_status == "failed"


@pytest.mark.asyncio
async def test_analyze_resume_provider_error(db: Session, test_resume: Resume, test_user: User):
    """Test generic AI provider error during analysis."""
    service = ResumeAnalysisService(db)
    
    # Mock AI provider to raise generic error
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.side_effect = AIProviderError("Provider failed")
        
        with pytest.raises(Exception) as exc_info:
            await service.analyze_resume(test_resume.id, test_user.id)
        
        assert exc_info.value.status_code == 500
        
        # Verify analysis was marked as failed
        repo = ResumeAnalysisRepository(db)
        analysis = repo.get_by_resume_id(test_resume.id, test_user.id)
        assert analysis.analysis_status == "failed"


@pytest.mark.asyncio
async def test_analyze_resume_invalid_response(db: Session, test_resume: Resume, test_user: User):
    """Test AI returning invalid JSON structure."""
    service = ResumeAnalysisService(db)
    
    # Mock AI provider to return invalid structure
    invalid_response = AIGenerationResult(
        content={"unexpected": "structure"},  # Missing required fields
        model="gemini-1.5-flash",
        provider="gemini",
    )
    
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = invalid_response
        
        # The service uses AIAnalysisResult validation which allows extra fields to be ignored
        # So it won't fail - it will just have empty/default values
        result = await service.analyze_resume(test_resume.id, test_user.id)
        
        # Verify it completed with default/empty values
        assert result.analysis_status == "completed"
        assert result.full_name is None
        assert len(result.skills.languages) == 0


def test_get_analysis(db: Session, test_resume: Resume, test_user: User):
    """Test retrieving existing analysis."""
    repo = ResumeAnalysisRepository(db)
    created = repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Test User",
        analysis_status="completed",
    )
    
    service = ResumeAnalysisService(db)
    result = service.get_analysis(test_resume.id, test_user.id)
    
    assert result is not None
    assert result.id == str(created.id)
    assert result.full_name == "Test User"


def test_get_analysis_not_found(db: Session, test_resume: Resume, test_user: User):
    """Test retrieving non-existent analysis."""
    service = ResumeAnalysisService(db)
    result = service.get_analysis(test_resume.id, test_user.id)
    
    assert result is None


def test_update_analysis(db: Session, test_resume: Resume, test_user: User):
    """Test updating analysis with manual corrections."""
    repo = ResumeAnalysisRepository(db)
    repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Original Name",
        professional_headline="Original Title",
        analysis_status="completed",
    )
    
    service = ResumeAnalysisService(db)
    update_data = {
        "full_name": "Corrected Name",
        "professional_headline": "Corrected Title",
    }
    
    result = service.update_analysis(test_resume.id, test_user.id, update_data)
    
    assert result.full_name == "Corrected Name"
    assert result.professional_headline == "Corrected Title"


def test_update_analysis_not_found(db: Session, test_resume: Resume, test_user: User):
    """Test updating non-existent analysis."""
    service = ResumeAnalysisService(db)
    
    with pytest.raises(Exception) as exc_info:
        service.update_analysis(test_resume.id, test_user.id, {"full_name": "Test"})
    
    assert "not found" in str(exc_info.value).lower()


# ============================================================================
# API Tests
# ============================================================================


@pytest.mark.asyncio
async def test_api_analyze_resume(client: TestClient, auth_headers, test_resume: Resume, mock_ai_response):
    """Test analyze resume API endpoint."""
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    service = ResumeAnalysisService(db)
    
    mock_result = AIGenerationResult(
        content=mock_ai_response,
        model="gemini-1.5-flash",
        provider="gemini",
    )
    
    with patch.object(service.ai_provider, "generate_structured", new_callable=AsyncMock) as mock_generate:
        mock_generate.return_value = mock_result
        
        # Patch the service creation
        with patch("app.api.v1.endpoints.resumes.ResumeAnalysisService", return_value=service):
            response = client.post(
                f"/api/v1/resumes/{test_resume.id}/analyze",
                headers=auth_headers,
            )
    
    assert response.status_code == 200
    data = response.json()
    assert data["resume_id"] == str(test_resume.id)
    assert data["full_name"] == "John Doe"
    assert data["analysis_status"] == "completed"


def test_api_get_analysis(client: TestClient, auth_headers, test_resume: Resume, test_user: User):
    """Test get analysis API endpoint."""
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    
    # Create analysis
    repo = ResumeAnalysisRepository(db)
    repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Test User",
        analysis_status="completed",
    )
    
    # Get analysis
    response = client.get(
        f"/api/v1/resumes/{test_resume.id}/analysis",
        headers=auth_headers,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["resume_id"] == str(test_resume.id)
    assert data["full_name"] == "Test User"


def test_api_get_analysis_not_found(client: TestClient, auth_headers, test_resume: Resume):
    """Test getting non-existent analysis."""
    response = client.get(
        f"/api/v1/resumes/{test_resume.id}/analysis",
        headers=auth_headers,
    )
    
    assert response.status_code == 404


def test_api_update_analysis(client: TestClient, auth_headers, test_resume: Resume, test_user: User):
    """Test update analysis API endpoint."""
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    
    # Create analysis
    repo = ResumeAnalysisRepository(db)
    repo.create(
        resume_id=test_resume.id,
        user_id=test_user.id,
        full_name="Original Name",
        analysis_status="completed",
    )
    
    # Update analysis
    update_data = {
        "full_name": "Updated Name",
        "professional_headline": "Updated Title",
    }
    
    response = client.patch(
        f"/api/v1/resumes/{test_resume.id}/analysis",
        headers=auth_headers,
        json=update_data,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["full_name"] == "Updated Name"
    assert data["professional_headline"] == "Updated Title"


def test_api_update_analysis_not_found(client: TestClient, auth_headers, test_resume: Resume):
    """Test updating non-existent analysis."""
    response = client.patch(
        f"/api/v1/resumes/{test_resume.id}/analysis",
        headers=auth_headers,
        json={"full_name": "Test"},
    )
    
    assert response.status_code == 404


def test_api_analyze_no_auth(client: TestClient, test_resume: Resume):
    """Test that analysis requires authentication."""
    response = client.post(f"/api/v1/resumes/{test_resume.id}/analyze")
    
    assert response.status_code in [401, 403]
