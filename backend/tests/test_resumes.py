"""Tests for resume upload and management functionality."""

import io
import uuid
from pathlib import Path

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.resume import Resume
from app.models.user import User
from app.repositories.resume_repository import ResumeRepository
from app.services.resume_service import ResumeService
from app.storage.local_storage import get_storage
from app.utils.file_validation import FileValidationError, validate_resume_file


# ============================================================================
# File Validation Tests
# ============================================================================


def test_validate_pdf_file():
    """Test PDF file validation."""
    # Create a minimal valid PDF
    pdf_content = b"%PDF-1.4\n%Test PDF\n1 0 obj\n<<>>\nendobj\nxref\n0 1\ntrailer\n<<>>\nstartxref\n18\n%%EOF"
    
    file_type, extension = validate_resume_file("test_resume.pdf", pdf_content)
    
    assert file_type == "pdf"
    assert extension == ".pdf"


def test_validate_docx_file():
    """Test DOCX file validation."""
    # DOCX files start with PK (ZIP format)
    docx_content = b"PK\x03\x04" + b"\x00" * 100
    
    file_type, extension = validate_resume_file("test_resume.docx", docx_content)
    
    assert file_type == "docx"
    assert extension == ".docx"


def test_validate_txt_file():
    """Test TXT file validation."""
    txt_content = b"This is a plain text resume with some content."
    
    file_type, extension = validate_resume_file("test_resume.txt", txt_content)
    
    assert file_type == "txt"
    assert extension == ".txt"


def test_validate_unsupported_extension():
    """Test validation fails for unsupported extension."""
    content = b"Some content"
    
    with pytest.raises(FileValidationError) as exc_info:
        validate_resume_file("test_resume.exe", content)
    
    assert "not supported" in str(exc_info.value).lower()


def test_validate_empty_file():
    """Test validation fails for empty file."""
    content = b""
    
    with pytest.raises(FileValidationError) as exc_info:
        validate_resume_file("test_resume.pdf", content)
    
    assert "empty" in str(exc_info.value).lower()


def test_validate_oversized_file():
    """Test validation fails for oversized file."""
    # Create content larger than 10MB
    content = b"x" * (11 * 1024 * 1024)
    
    with pytest.raises(FileValidationError) as exc_info:
        validate_resume_file("test_resume.pdf", content)
    
    assert "size exceeds" in str(exc_info.value).lower()


def test_validate_invalid_pdf_content():
    """Test validation fails when PDF content doesn't match extension."""
    content = b"This is not a PDF file"
    
    with pytest.raises(FileValidationError) as exc_info:
        validate_resume_file("test_resume.pdf", content)
    
    assert "does not match" in str(exc_info.value).lower()


def test_validate_invalid_txt_encoding():
    """Test validation fails for invalid text encoding."""
    # Invalid UTF-8 sequence
    content = b"\xff\xfe\x00\x00"
    
    with pytest.raises(FileValidationError) as exc_info:
        validate_resume_file("test_resume.txt", content)
    
    assert "not valid" in str(exc_info.value).lower()


# ============================================================================
# Repository Tests
# ============================================================================


def test_create_resume(db: Session, test_user: User):
    """Test creating a resume record."""
    repo = ResumeRepository(db)
    
    resume = repo.create(
        user_id=test_user.id,
        original_filename="test_resume.pdf",
        storage_key=f"resumes/{test_user.id}/test-id",
        file_size=1024,
        file_type="pdf",
        extracted_text="Test resume content",
        parsing_status="success",
    )
    
    assert resume.id is not None
    assert resume.user_id == test_user.id
    assert resume.original_filename == "test_resume.pdf"
    assert resume.file_size == 1024
    assert resume.parsing_status == "success"
    assert resume.is_active is False


def test_get_resume_by_id(db: Session, test_user: User):
    """Test retrieving a resume by ID."""
    repo = ResumeRepository(db)
    
    # Create resume
    resume = repo.create(
        user_id=test_user.id,
        original_filename="test_resume.pdf",
        storage_key=f"resumes/{test_user.id}/test-id",
        file_size=1024,
        file_type="pdf",
    )
    
    # Retrieve resume
    retrieved = repo.get_by_id(resume.id, test_user.id)
    
    assert retrieved is not None
    assert retrieved.id == resume.id
    assert retrieved.user_id == test_user.id


def test_get_resume_by_id_wrong_user(db: Session, test_user: User, test_user_2: User):
    """Test that user cannot access another user's resume."""
    repo = ResumeRepository(db)
    
    # Create resume for user 1
    resume = repo.create(
        user_id=test_user.id,
        original_filename="test_resume.pdf",
        storage_key=f"resumes/{test_user.id}/test-id",
        file_size=1024,
        file_type="pdf",
    )
    
    # Try to retrieve with user 2
    retrieved = repo.get_by_id(resume.id, test_user_2.id)
    
    assert retrieved is None


def test_get_user_resumes(db: Session, test_user: User):
    """Test retrieving all resumes for a user."""
    repo = ResumeRepository(db)
    
    # Create multiple resumes
    for i in range(3):
        repo.create(
            user_id=test_user.id,
            original_filename=f"test_resume_{i}.pdf",
            storage_key=f"resumes/{test_user.id}/test-id-{i}",
            file_size=1024,
            file_type="pdf",
        )
    
    # Retrieve resumes
    resumes, total = repo.get_by_user(test_user.id)
    
    assert total == 3
    assert len(resumes) == 3


def test_get_user_resumes_pagination(db: Session, test_user: User):
    """Test resume listing with pagination."""
    repo = ResumeRepository(db)
    
    # Create 5 resumes
    for i in range(5):
        repo.create(
            user_id=test_user.id,
            original_filename=f"test_resume_{i}.pdf",
            storage_key=f"resumes/{test_user.id}/test-id-{i}",
            file_size=1024,
            file_type="pdf",
        )
    
    # Get first page
    resumes, total = repo.get_by_user(test_user.id, skip=0, limit=2)
    
    assert total == 5
    assert len(resumes) == 2
    
    # Get second page
    resumes, total = repo.get_by_user(test_user.id, skip=2, limit=2)
    
    assert total == 5
    assert len(resumes) == 2


def test_set_active_resume(db: Session, test_user: User):
    """Test setting a resume as active."""
    repo = ResumeRepository(db)
    
    # Create two resumes
    resume1 = repo.create(
        user_id=test_user.id,
        original_filename="resume1.pdf",
        storage_key=f"resumes/{test_user.id}/resume1",
        file_size=1024,
        file_type="pdf",
    )
    
    resume2 = repo.create(
        user_id=test_user.id,
        original_filename="resume2.pdf",
        storage_key=f"resumes/{test_user.id}/resume2",
        file_size=1024,
        file_type="pdf",
    )
    
    # Set resume1 as active
    repo.set_active(resume1, test_user.id)
    db.refresh(resume1)
    
    assert resume1.is_active is True
    
    # Set resume2 as active
    repo.set_active(resume2, test_user.id)
    db.refresh(resume1)
    db.refresh(resume2)
    
    # Only resume2 should be active
    assert resume1.is_active is False
    assert resume2.is_active is True


def test_get_active_resume(db: Session, test_user: User):
    """Test retrieving the active resume."""
    repo = ResumeRepository(db)
    
    # Create resume and set as active
    resume = repo.create(
        user_id=test_user.id,
        original_filename="resume.pdf",
        storage_key=f"resumes/{test_user.id}/resume",
        file_size=1024,
        file_type="pdf",
    )
    
    repo.set_active(resume, test_user.id)
    
    # Retrieve active resume
    active = repo.get_active_resume(test_user.id)
    
    assert active is not None
    assert active.id == resume.id
    assert active.is_active is True


def test_delete_resume(db: Session, test_user: User):
    """Test deleting a resume."""
    repo = ResumeRepository(db)
    
    # Create resume
    resume = repo.create(
        user_id=test_user.id,
        original_filename="resume.pdf",
        storage_key=f"resumes/{test_user.id}/resume",
        file_size=1024,
        file_type="pdf",
    )
    
    resume_id = resume.id
    
    # Delete resume
    repo.delete(resume)
    
    # Verify deletion
    retrieved = repo.get_by_id(resume_id, test_user.id)
    assert retrieved is None


# ============================================================================
# API Tests
# ============================================================================


@pytest.fixture
def valid_pdf_content():
    """Create valid PDF content for testing."""
    return b"%PDF-1.4\n%Test PDF\n1 0 obj\n<<>>\nendobj\nxref\n0 1\ntrailer\n<<>>\nstartxref\n18\n%%EOF"


@pytest.fixture
def valid_txt_content():
    """Create valid TXT content for testing."""
    return (
        b"John Doe\n"
        b"Software Engineer\n"
        b"john.doe@example.com\n"
        b"\n"
        b"EXPERIENCE:\n"
        b"Senior Developer at Tech Corp (2020-2024)\n"
        b"- Developed scalable applications\n"
        b"- Led team of 5 engineers\n"
    )


def test_upload_txt_resume(client: TestClient, auth_headers, valid_txt_content):
    """Test uploading a valid TXT resume."""
    files = {"file": ("my_resume.txt", valid_txt_content, "text/plain")}
    
    response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    assert data["parsing_status"] in ["success", "pending"]
    assert "message" in data


def test_upload_resume_no_auth(client: TestClient, valid_txt_content):
    """Test that upload requires authentication."""
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    
    response = client.post("/api/v1/resumes/upload", files=files)
    
    # Accept both 401 (Unauthorized) and 403 (Forbidden) as valid auth failures
    assert response.status_code in [401, 403]


def test_upload_resume_invalid_extension(client: TestClient, auth_headers):
    """Test uploading file with invalid extension."""
    content = b"Some content"
    files = {"file": ("resume.exe", content, "application/octet-stream")}
    
    response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    
    assert response.status_code == 400
    assert "not supported" in response.json()["detail"].lower()


def test_upload_resume_empty_file(client: TestClient, auth_headers):
    """Test uploading empty file."""
    files = {"file": ("resume.pdf", b"", "application/pdf")}
    
    response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    
    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()


def test_list_resumes(client: TestClient, auth_headers, valid_txt_content):
    """Test listing user's resumes."""
    # Upload a resume first
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    client.post("/api/v1/resumes/upload", files=files, headers=auth_headers)
    
    # List resumes
    response = client.get("/api/v1/resumes", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] > 0
    assert len(data["items"]) > 0


def test_list_resumes_empty(client: TestClient, auth_headers):
    """Test listing resumes when none exist."""
    response = client.get("/api/v1/resumes", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["items"]) == 0


def test_get_resume_detail(client: TestClient, auth_headers, valid_txt_content):
    """Test getting resume details."""
    # Upload a resume
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Get resume details
    response = client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == resume_id
    assert data["original_filename"] == "resume.txt"
    assert data["file_type"] == "txt"


def test_get_resume_not_found(client: TestClient, auth_headers):
    """Test getting non-existent resume."""
    fake_id = str(uuid.uuid4())
    response = client.get(f"/api/v1/resumes/{fake_id}", headers=auth_headers)
    
    assert response.status_code == 404


def test_get_resume_wrong_user(client: TestClient, auth_headers, valid_txt_content):
    """Test that user cannot access another user's resume."""
    # Upload resume as user 1
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Create second user and login
    from app.models.user import User
    from app.core.security import get_password_hash
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    user2 = User(
        email="other@example.com",
        full_name="Other User",
        hashed_password=get_password_hash("TestPass123!@#"),
        is_active=True,
        is_verified=True,
    )
    db.add(user2)
    db.commit()
    
    # Login as user 2
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "other@example.com", "password": "TestPass123!@#"},
    )
    user2_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    
    # Try to access user 1's resume
    response = client.get(f"/api/v1/resumes/{resume_id}", headers=user2_headers)
    
    assert response.status_code == 404


def test_activate_resume(client: TestClient, auth_headers, valid_txt_content):
    """Test activating a resume."""
    # Upload a resume
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Activate the resume
    response = client.patch(
        f"/api/v1/resumes/{resume_id}/activate",
        headers=auth_headers,
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == resume_id
    assert data["is_active"] is True


def test_activate_resume_switches_active(client: TestClient, auth_headers, valid_txt_content):
    """Test that activating a resume deactivates the previous active resume."""
    # Upload two resumes
    files1 = {"file": ("resume1.txt", valid_txt_content, "text/plain")}
    response1 = client.post(
        "/api/v1/resumes/upload",
        files=files1,
        headers=auth_headers,
    )
    resume_id_1 = response1.json()["id"]
    
    files2 = {"file": ("resume2.txt", valid_txt_content, "text/plain")}
    response2 = client.post(
        "/api/v1/resumes/upload",
        files=files2,
        headers=auth_headers,
    )
    resume_id_2 = response2.json()["id"]
    
    # Activate first resume
    client.patch(f"/api/v1/resumes/{resume_id_1}/activate", headers=auth_headers)
    
    # Activate second resume
    client.patch(f"/api/v1/resumes/{resume_id_2}/activate", headers=auth_headers)
    
    # Check that only second resume is active
    response1 = client.get(f"/api/v1/resumes/{resume_id_1}", headers=auth_headers)
    response2 = client.get(f"/api/v1/resumes/{resume_id_2}", headers=auth_headers)
    
    assert response1.json()["is_active"] is False
    assert response2.json()["is_active"] is True


def test_delete_resume(client: TestClient, auth_headers, valid_txt_content):
    """Test deleting a resume."""
    # Upload a resume
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Delete the resume
    response = client.delete(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    
    assert response.status_code == 204
    
    # Verify deletion
    get_response = client.get(f"/api/v1/resumes/{resume_id}", headers=auth_headers)
    assert get_response.status_code == 404


def test_delete_resume_wrong_user(client: TestClient, auth_headers, valid_txt_content):
    """Test that user cannot delete another user's resume."""
    # Upload resume as user 1
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Create and login as user 2
    from app.models.user import User
    from app.core.security import get_password_hash
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    user2 = User(
        email="other2@example.com",
        full_name="Other User",
        hashed_password=get_password_hash("TestPass123!@#"),
        is_active=True,
        is_verified=True,
    )
    db.add(user2)
    db.commit()
    
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "other2@example.com", "password": "TestPass123!@#"},
    )
    user2_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    
    # Try to delete user 1's resume
    response = client.delete(f"/api/v1/resumes/{resume_id}", headers=user2_headers)
    
    assert response.status_code == 404


def test_download_resume(client: TestClient, auth_headers, valid_txt_content):
    """Test downloading a resume."""
    # Upload a resume
    files = {"file": ("my_resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Download the resume
    response = client.get(
        f"/api/v1/resumes/{resume_id}/download",
        headers=auth_headers,
    )
    
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/plain; charset=utf-8"
    assert "attachment" in response.headers["content-disposition"]
    assert response.content == valid_txt_content


def test_download_resume_wrong_user(client: TestClient, auth_headers, valid_txt_content):
    """Test that user cannot download another user's resume."""
    # Upload resume as user 1
    files = {"file": ("resume.txt", valid_txt_content, "text/plain")}
    upload_response = client.post(
        "/api/v1/resumes/upload",
        files=files,
        headers=auth_headers,
    )
    resume_id = upload_response.json()["id"]
    
    # Create and login as user 2
    from app.models.user import User
    from app.core.security import get_password_hash
    from app.db.session import get_db
    from app.main import app as fastapi_app
    
    db = next(fastapi_app.dependency_overrides[get_db]())
    user2 = User(
        email="download@example.com",
        full_name="Download User",
        hashed_password=get_password_hash("TestPass123!@#"),
        is_active=True,
        is_verified=True,
    )
    db.add(user2)
    db.commit()
    
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "download@example.com", "password": "TestPass123!@#"},
    )
    user2_headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    
    # Try to download user 1's resume
    response = client.get(
        f"/api/v1/resumes/{resume_id}/download",
        headers=user2_headers,
    )
    
    assert response.status_code == 404
