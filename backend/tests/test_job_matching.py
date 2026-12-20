"""Tests for job matching functionality."""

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
)
from app.models.job_match import JobMatch
from app.models.resume import Resume
from app.models.resume_analysis import ResumeAnalysis
from app.models.user import User
from app.repositories.job_match_repository import JobMatchRepository
from app.services.job_matching_service import JobMatchingService


# ============================================================================
# Test Data
# ============================================================================


@pytest.fixture
def sample_job_description():
    """Sample job description for testing."""
    return """
Senior Software Engineer

We are seeking an experienced Senior Software Engineer to join our team.

Requirements:
- 5+ years of professional software development experience
- Strong proficiency in Python and JavaScript
- Experience with React and Django frameworks
- PostgreSQL database experience
- AWS cloud platform experience
- Bachelor's degree in Computer Science or related field

Preferred Skills:
- FastAPI framework knowledge
- Docker and Kubernetes experience
- Redis caching
- CI/CD pipelines

Responsibilities:
- Design and implement scalable microservices
- Mentor junior developers
- Code reviews and technical documentation
"""


@pytest.fixture
def mock_job_analysis_result():
    """Mock AI response for job requirements analysis."""
    return {
        "required_skills": {
            "languages": ["Python", "JavaScript"],
            "frameworks": ["React", "Django"],
            "databases": ["PostgreSQL"],
            "tools": [],
            "cloud": ["AWS"],
            "other": [],
        },
        "preferred_skills": {
            "languages": [],
            "frameworks": ["FastAPI"],
            "databases": ["Redis"],
            "tools": ["Docker", "Kubernetes"],
            "cloud": [],
            "other": [],
        },
        "required_experience_years": 5,
        "required_education": "Bachelor's degree in Computer Science",
    }


@pytest.fixture
def mock_match_analysis_result():
    """Mock AI response for match analysis."""
    return {
        "experience_match_analysis": "Candidate has relevant experience in full-stack development with modern frameworks.",
        "education_match_analysis": "Candidate holds a Bachelor's degree in Computer Science, meeting the requirement.",
        "recommendations": "Consider highlighting your AWS experience and FastAPI knowledge during the interview.",
        "strengths": [
            "Strong Python and JavaScript skills",
            "Experience with React and Django",
            "PostgreSQL database expertise",
        ],
        "gaps": [
            "Limited Kubernetes experience mentioned",
            "No explicit CI/CD pipeline experience",
        ],
    }


@pytest.fixture
def sample_resume_analysis(db: Session, test_user: User) -> ResumeAnalysis:
    """Create a sample resume analysis for testing."""
    resume = Resume(
        user_id=test_user.id,
        original_filename="test_resume.pdf",
        storage_key="resumes/test123.pdf",
        file_size=50000,
        file_type="pdf",
        extracted_text="Sample resume text",
        parsing_status="success",
        is_active=True,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    analysis = ResumeAnalysis(
        resume_id=resume.id,
        user_id=test_user.id,
        full_name="John Doe",
        professional_headline="Senior Software Engineer",
        professional_summary="Experienced developer",
        skills={
            "languages": ["Python", "JavaScript", "TypeScript"],
            "frameworks": ["React", "Django", "FastAPI"],
            "databases": ["PostgreSQL", "MongoDB"],
            "tools": ["Git", "Docker"],
            "cloud": ["AWS"],
            "other": [],
        },
        experience=[
            {
                "title": "Senior Software Engineer",
                "company": "Tech Corp",
                "duration": "3 years",
                "responsibilities": ["Led development of microservices"],
            }
        ],
        education=[
            {
                "degree": "Bachelor of Science in Computer Science",
                "institution": "University",
                "year": "2018",
            }
        ],
        analysis_status="completed",
        analyzed_at=datetime.now(timezone.utc),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return analysis


# ============================================================================
# Service Tests
# ============================================================================


class TestJobMatchingService:
    """Tests for JobMatchingService."""

    @pytest.mark.asyncio
    async def test_create_job_match_success(
        self,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
        sample_job_description: str,
        mock_job_analysis_result: dict,
        mock_match_analysis_result: dict,
    ):
        """Test successful job match creation."""
        service = JobMatchingService(db)

        # Mock AI provider responses
        with patch.object(service.ai_provider, 'generate_structured', new_callable=AsyncMock) as mock_ai:
            # First call returns job analysis, second call returns match analysis
            mock_ai.side_effect = [
                AIGenerationResult(
                    content=mock_job_analysis_result,
                    model="gemini-1.5-flash",
                    provider="gemini",
                    tokens_used=500,
                ),
                AIGenerationResult(
                    content=mock_match_analysis_result,
                    model="gemini-1.5-flash",
                    provider="gemini",
                    tokens_used=300,
                ),
            ]

            from app.schemas.job_match import JobMatchRequest

            job_data = JobMatchRequest(
                job_title="Senior Software Engineer",
                company_name="Acme Corp",
                job_description=sample_job_description,
            )

            result = await service.create_job_match(
                resume_id=sample_resume_analysis.resume_id,
                user_id=test_user.id,
                job_data=job_data,
            )

            # Verify result
            assert result.job_title == "Senior Software Engineer"
            assert result.company_name == "Acme Corp"
            assert result.overall_match_score > 0
            assert result.required_skills_score >= 0
            assert result.preferred_skills_score >= 0
            assert result.experience_score >= 0
            assert result.education_score >= 0

            # Verify deterministic scoring
            # Candidate has Python, JavaScript (2/2 required languages) = 100%
            # Candidate has React, Django (2/2 required frameworks) = 100%
            # Candidate has PostgreSQL (1/1 required databases) = 100%
            # Overall required skills = 100%
            assert result.required_skills_score == 100

    @pytest.mark.asyncio
    async def test_create_job_match_resume_not_found(
        self, db: Session, test_user: User, sample_job_description: str
    ):
        """Test job match creation with non-existent resume."""
        service = JobMatchingService(db)

        from app.schemas.job_match import JobMatchRequest

        job_data = JobMatchRequest(
            job_title="Senior Software Engineer",
            company_name="Acme Corp",
            job_description=sample_job_description,
        )

        with pytest.raises(HTTPException) as exc_info:
            await service.create_job_match(
                resume_id=uuid.uuid4(),
                user_id=test_user.id,
                job_data=job_data,
            )

        assert exc_info.value.status_code == 404
        assert "Resume not found" in str(exc_info.value.detail)

    @pytest.mark.asyncio
    async def test_create_job_match_no_analysis(
        self, db: Session, test_user: User, sample_job_description: str
    ):
        """Test job match creation without resume analysis."""
        resume = Resume(
            user_id=test_user.id,
            original_filename="test_resume.pdf",
            storage_key="resumes/test123.pdf",
            file_size=50000,
            file_type="pdf",
            extracted_text="Sample resume text",
            parsing_status="success",
            is_active=True,
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)

        service = JobMatchingService(db)

        from app.schemas.job_match import JobMatchRequest

        job_data = JobMatchRequest(
            job_title="Senior Software Engineer",
            company_name="Acme Corp",
            job_description=sample_job_description,
        )

        with pytest.raises(HTTPException) as exc_info:
            await service.create_job_match(
                resume_id=resume.id,
                user_id=test_user.id,
                job_data=job_data,
            )

        assert exc_info.value.status_code == 400
        assert "analyzed before job matching" in str(exc_info.value.detail).lower()

    @pytest.mark.asyncio
    async def test_create_job_match_ai_timeout(
        self,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
        sample_job_description: str,
    ):
        """Test job match creation with AI timeout."""
        service = JobMatchingService(db)

        with patch.object(service.ai_provider, 'generate_structured', new_callable=AsyncMock) as mock_ai:
            mock_ai.side_effect = AITimeoutError("Generation timed out")

            from app.schemas.job_match import JobMatchRequest

            job_data = JobMatchRequest(
                job_title="Senior Software Engineer",
                company_name="Acme Corp",
                job_description=sample_job_description,
            )

            with pytest.raises(HTTPException) as exc_info:
                await service.create_job_match(
                    resume_id=sample_resume_analysis.resume_id,
                    user_id=test_user.id,
                    job_data=job_data,
                )

            assert exc_info.value.status_code == 504

    @pytest.mark.asyncio
    async def test_create_job_match_ai_quota_error(
        self,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
        sample_job_description: str,
    ):
        """Test job match creation with API quota error."""
        service = JobMatchingService(db)

        with patch.object(service.ai_provider, 'generate_structured', new_callable=AsyncMock) as mock_ai:
            mock_ai.side_effect = AIQuotaError("API quota exceeded")

            from app.schemas.job_match import JobMatchRequest

            job_data = JobMatchRequest(
                job_title="Senior Software Engineer",
                company_name="Acme Corp",
                job_description=sample_job_description,
            )

            with pytest.raises(HTTPException) as exc_info:
                await service.create_job_match(
                    resume_id=sample_resume_analysis.resume_id,
                    user_id=test_user.id,
                    job_data=job_data,
                )

            assert exc_info.value.status_code == 429

    def test_skills_scoring(self, db: Session):
        """Test deterministic skills scoring."""
        service = JobMatchingService(db)

        # Test perfect match
        matched = {
            "languages": ["Python", "JavaScript"],
            "frameworks": ["React"],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
        score = service._calculate_skills_score(matched, total_required=3)
        assert score == 100  # 3/3 = 100%

        # Test partial match
        matched = {
            "languages": ["Python"],
            "frameworks": [],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
        score = service._calculate_skills_score(matched, total_required=3)
        assert score == 33  # 1/3 ≈ 33%

        # Test no match
        matched = {
            "languages": [],
            "frameworks": [],
            "databases": [],
            "tools": [],
            "cloud": [],
            "other": [],
        }
        score = service._calculate_skills_score(matched, total_required=3)
        assert score == 0  # 0/3 = 0%

    def test_overall_score_calculation(self, db: Session):
        """Test overall score calculation with correct weights."""
        service = JobMatchingService(db)

        overall = service._calculate_overall_score(
            required_skills_score=100,
            preferred_skills_score=50,
            experience_score=80,
            education_score=100,
        )

        # Formula: 100*0.5 + 50*0.2 + 80*0.2 + 100*0.1
        # = 50 + 10 + 16 + 10 = 86
        assert overall == 86

    def test_get_job_match(
        self, db: Session, test_user: User, sample_resume_analysis: ResumeAnalysis
    ):
        """Test getting a specific job match."""
        # Create a job match
        repo = JobMatchRepository(db)
        match = repo.create(
            resume_id=sample_resume_analysis.resume_id,
            user_id=test_user.id,
            job_title="Test Job",
            job_description="Test description",
            overall_match_score=75,
        )

        service = JobMatchingService(db)
        result = service.get_job_match(match.id, test_user.id)

        assert result.id == str(match.id)
        assert result.job_title == "Test Job"
        assert result.overall_match_score == 75

    def test_get_job_match_not_found(self, db: Session, test_user: User):
        """Test getting non-existent job match."""
        service = JobMatchingService(db)

        with pytest.raises(HTTPException) as exc_info:
            service.get_job_match(uuid.uuid4(), test_user.id)

        assert exc_info.value.status_code == 404

    def test_list_matches_for_resume(
        self, db: Session, test_user: User, sample_resume_analysis: ResumeAnalysis
    ):
        """Test listing all matches for a resume."""
        repo = JobMatchRepository(db)

        # Create multiple matches
        for i in range(3):
            repo.create(
                resume_id=sample_resume_analysis.resume_id,
                user_id=test_user.id,
                job_title=f"Job {i}",
                job_description=f"Description {i}",
                overall_match_score=70 + i * 10,
            )

        service = JobMatchingService(db)
        matches, total = service.list_matches_for_resume(
            sample_resume_analysis.resume_id, test_user.id
        )

        assert total == 3
        assert len(matches) == 3
        # Verify ordered by created_at desc (most recent first)
        assert matches[0].job_title == "Job 2"

    def test_delete_job_match(
        self, db: Session, test_user: User, sample_resume_analysis: ResumeAnalysis
    ):
        """Test deleting a job match."""
        repo = JobMatchRepository(db)
        match = repo.create(
            resume_id=sample_resume_analysis.resume_id,
            user_id=test_user.id,
            job_title="Test Job",
            job_description="Test description",
            overall_match_score=75,
        )

        service = JobMatchingService(db)
        service.delete_job_match(match.id, test_user.id)

        # Verify deleted
        with pytest.raises(HTTPException):
            service.get_job_match(match.id, test_user.id)


# ============================================================================
# API Tests
# ============================================================================


class TestJobMatchingAPI:
    """Tests for job matching API endpoints."""

    @pytest.mark.asyncio
    async def test_create_job_match_endpoint(
        self,
        client: TestClient,
        auth_headers: dict,
        sample_resume_analysis: ResumeAnalysis,
        sample_job_description: str,
        mock_job_analysis_result: dict,
        mock_match_analysis_result: dict,
    ):
        """Test POST /job-matches/resumes/{id}/match endpoint."""
        with patch(
            'app.services.job_matching_service.AIProviderFactory.get_default_provider'
        ) as mock_provider_factory:
            mock_provider = AsyncMock()
            mock_provider.generate_structured.side_effect = [
                AIGenerationResult(
                    content=mock_job_analysis_result,
                    model="gemini-1.5-flash",
                    provider="gemini",
                    tokens_used=500,
                ),
                AIGenerationResult(
                    content=mock_match_analysis_result,
                    model="gemini-1.5-flash",
                    provider="gemini",
                    tokens_used=300,
                ),
            ]
            mock_provider_factory.return_value = mock_provider

            response = client.post(
                f"/api/v1/job-matches/resumes/{sample_resume_analysis.resume_id}/match",
                headers=auth_headers,
                json={
                    "job_title": "Senior Software Engineer",
                    "company_name": "Acme Corp",
                    "job_description": sample_job_description,
                },
            )

            assert response.status_code == 201
            data = response.json()
            assert data["job_title"] == "Senior Software Engineer"
            assert data["company_name"] == "Acme Corp"
            assert "overall_match_score" in data
            assert data["overall_match_score"] >= 0

    def test_get_job_match_endpoint(
        self,
        client: TestClient,
        auth_headers: dict,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
    ):
        """Test GET /job-matches/matches/{id} endpoint."""
        repo = JobMatchRepository(db)
        match = repo.create(
            resume_id=sample_resume_analysis.resume_id,
            user_id=test_user.id,
            job_title="Test Job",
            job_description="Test description",
            overall_match_score=75,
        )

        response = client.get(
            f"/api/v1/job-matches/matches/{match.id}",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["job_title"] == "Test Job"
        assert data["overall_match_score"] == 75

    def test_list_resume_matches_endpoint(
        self,
        client: TestClient,
        auth_headers: dict,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
    ):
        """Test GET /job-matches/resumes/{id}/matches endpoint."""
        repo = JobMatchRepository(db)

        for i in range(2):
            repo.create(
                resume_id=sample_resume_analysis.resume_id,
                user_id=test_user.id,
                job_title=f"Job {i}",
                job_description=f"Description {i}",
                overall_match_score=70 + i * 10,
            )

        response = client.get(
            f"/api/v1/job-matches/resumes/{sample_resume_analysis.resume_id}/matches",
            headers=auth_headers,
        )

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2
        assert len(data["items"]) == 2

    def test_delete_job_match_endpoint(
        self,
        client: TestClient,
        auth_headers: dict,
        db: Session,
        test_user: User,
        sample_resume_analysis: ResumeAnalysis,
    ):
        """Test DELETE /job-matches/matches/{id} endpoint."""
        repo = JobMatchRepository(db)
        match = repo.create(
            resume_id=sample_resume_analysis.resume_id,
            user_id=test_user.id,
            job_title="Test Job",
            job_description="Test description",
            overall_match_score=75,
        )

        response = client.delete(
            f"/api/v1/job-matches/matches/{match.id}",
            headers=auth_headers,
        )

        assert response.status_code == 204

        # Verify deleted
        response = client.get(
            f"/api/v1/job-matches/matches/{match.id}",
            headers=auth_headers,
        )
        assert response.status_code == 404
