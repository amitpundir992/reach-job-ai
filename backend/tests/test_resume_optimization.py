"""Tests for evidence-grounded resume optimization."""

import uuid

import pytest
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
from app.models.resume_optimization import ResumeOptimization
from app.models.user import User

RESUME_TEXT = "Python developer. Built an API with FastAPI."


class FakeProvider:
    def __init__(self, content=None, error=None):
        self.content = content or {"suggestions": []}
        self.error = error
        self.calls = 0

    async def generate_structured(self, **kwargs):
        self.calls += 1
        if self.error:
            raise self.error
        return AIGenerationResult(
            content=self.content,
            model="test-model",
            provider="test",
        )


@pytest.fixture
def optimization_records(db: Session, test_user: User):
    resume = Resume(
        user_id=test_user.id,
        original_filename="resume.txt",
        storage_key="resumes/optimization-test.txt",
        file_size=len(RESUME_TEXT),
        file_type="txt",
        extracted_text=RESUME_TEXT,
        parsing_status="success",
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    analysis = ResumeAnalysis(
        resume_id=resume.id,
        user_id=test_user.id,
        professional_headline="Python developer",
        professional_summary=None,
        skills={"languages": ["Python"], "frameworks": ["FastAPI"]},
        experience=[{
            "title": "Developer",
            "company": "Unlisted",
            "duration": None,
            "responsibilities": ["Built an API with FastAPI."],
        }],
        projects=[],
        education=[],
        analysis_status="completed",
    )
    match = JobMatch(
        resume_id=resume.id,
        user_id=test_user.id,
        job_title="Backend Engineer",
        company_name="Example",
        job_description="Build reliable backend services with Python and Kubernetes.",
        required_skills={"languages": ["Python"], "tools": ["Kubernetes"]},
        preferred_skills={"frameworks": ["FastAPI"]},
    )
    db.add_all([analysis, match])
    db.commit()
    db.refresh(match)
    return resume, match


def _suggestion_response(
    *,
    source_quote: str = "Built an API with FastAPI.",
    optimized_text: str = "Built an API using FastAPI.",
):
    return {
        "suggestions": [
            {
                "category": "experience",
                "original_text": source_quote,
                "optimized_text": optimized_text,
                "rationale": "Bring the directly relevant API work forward.",
                "evidence_quotes": [source_quote],
            }
        ]
    }


def _install_provider(monkeypatch, provider):
    monkeypatch.setattr(
        "app.services.resume_optimization_service.AIProviderFactory.get_default_provider",
        lambda: provider,
    )


def test_generate_caches_result_and_persists_decision(
    client: TestClient, auth_headers, optimization_records, monkeypatch, db: Session
):
    resume, match = optimization_records
    provider = FakeProvider(content=_suggestion_response())
    _install_provider(monkeypatch, provider)
    payload = {"resume_id": str(resume.id), "job_match_id": str(match.id)}

    generated = client.post(
        "/api/v1/resume-optimizations", json=payload, headers=auth_headers
    )

    assert generated.status_code == 201
    data = generated.json()
    assert data["suggestions"][0]["evidence_quotes"] == ["Built an API with FastAPI."]
    assert any(item["keyword"] == "Kubernetes" and item["status"] == "not_in_resume"
               for item in data["missing_keywords"])

    suggestion_id = data["suggestions"][0]["id"]
    decision = client.patch(
        f"/api/v1/resume-optimizations/{data['id']}/suggestions/{suggestion_id}",
        json={"decision": "accepted"},
        headers=auth_headers,
    )
    assert decision.status_code == 200
    assert decision.json()["suggestions"][0]["decision"] == "accepted"

    cached = client.post(
        "/api/v1/resume-optimizations", json=payload, headers=auth_headers
    )
    assert cached.status_code == 201
    assert cached.json()["suggestions"][0]["decision"] == "accepted"
    assert provider.calls == 1
    assert db.query(ResumeOptimization).count() == 1
    assert db.query(Resume).filter(Resume.id == resume.id).one().extracted_text == RESUME_TEXT


def test_rejects_unowned_or_unrelated_resume_and_match(
    client: TestClient, auth_headers, optimization_records, test_user_2: User, db: Session
):
    resume, match = optimization_records
    other_resume = Resume(
        user_id=test_user_2.id,
        original_filename="other.txt",
        storage_key="resumes/other-optimization-test.txt",
        file_size=10,
        file_type="txt",
        extracted_text="Some other resume text",
        parsing_status="success",
    )
    db.add(other_resume)
    db.commit()
    db.refresh(other_resume)
    other_match = JobMatch(
        resume_id=other_resume.id,
        user_id=test_user_2.id,
        job_title="Other role",
        job_description="A different job description.",
    )
    db.add(other_match)
    db.commit()

    response = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": str(resume.id), "job_match_id": str(other_match.id)},
        headers=auth_headers,
    )
    assert response.status_code == 404

    response = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": str(other_resume.id), "job_match_id": str(match.id)},
        headers=auth_headers,
    )
    assert response.status_code == 404


def test_rejects_invalid_request_ids(client: TestClient, auth_headers):
    response = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": "not-a-uuid", "job_match_id": str(uuid.uuid4())},
        headers=auth_headers,
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "ai_content",
    [
        _suggestion_response(source_quote="I led a team of 10 engineers."),
        _suggestion_response(optimized_text="Built an API saving 50 hours with FastAPI."),
    ],
)
def test_rejects_ungrounded_or_fabricated_ai_output(
    client: TestClient, auth_headers, optimization_records, monkeypatch, db: Session, ai_content
):
    resume, match = optimization_records
    _install_provider(monkeypatch, FakeProvider(content=ai_content))

    response = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": str(resume.id), "job_match_id": str(match.id)},
        headers=auth_headers,
    )

    assert response.status_code == 502
    assert db.query(ResumeOptimization).count() == 0


@pytest.mark.parametrize(
    ("provider_error", "status_code"),
    [
        (AIProviderError("provider unavailable"), 502),
        (AIQuotaError("quota exceeded"), 429),
        (AITimeoutError("request timed out"), 504),
    ],
)
def test_ai_provider_failure_is_reported_without_persisting(
    client: TestClient,
    auth_headers,
    optimization_records,
    monkeypatch,
    db: Session,
    provider_error,
    status_code,
):
    resume, match = optimization_records
    _install_provider(monkeypatch, FakeProvider(error=provider_error))

    response = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": str(resume.id), "job_match_id": str(match.id)},
        headers=auth_headers,
    )

    assert response.status_code == status_code
    assert db.query(ResumeOptimization).count() == 0


def test_optimization_read_is_user_scoped(
    client: TestClient, auth_headers, optimization_records, monkeypatch, test_user_2: User
):
    resume, match = optimization_records
    _install_provider(monkeypatch, FakeProvider())
    generated = client.post(
        "/api/v1/resume-optimizations",
        json={"resume_id": str(resume.id), "job_match_id": str(match.id)},
        headers=auth_headers,
    )
    assert generated.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": test_user_2.email, "password": "TestPass123!@#"},
    )
    assert login.status_code == 200
    other_headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.get(
        f"/api/v1/resume-optimizations/{generated.json()['id']}",
        headers=other_headers,
    )
    assert response.status_code == 404
