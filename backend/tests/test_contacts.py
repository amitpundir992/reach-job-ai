"""Tests for contact intelligence features."""

import pytest
import uuid
from datetime import datetime, timezone

from app.models.contact import Contact, ContactSource, CompanyContact, ContactResearchRun
from app.models.company import Company
from app.models.user import User
from app.repositories.contact_repository import (
    ContactRepository,
    ContactSourceRepository,
    CompanyContactRepository,
    ContactResearchRunRepository,
)
from app.services.relevance_scoring import RelevanceScorer
from app.utils.normalization import normalize_person_name


def test_normalize_person_name():
    """Test person name normalization."""
    assert normalize_person_name("Dr. John Smith Jr.") == "john smith"
    assert normalize_person_name("Jane Doe") == "jane doe"
    assert normalize_person_name("Prof. Alice Johnson PhD") == "alice johnson"


def test_relevance_scorer_founders():
    """Test relevance scoring for founders."""
    score, explanation, factors = RelevanceScorer.calculate_relevance_score("Founder & CEO")
    assert score >= 0.95
    assert "founder" in factors.get("position_match", "").lower()


def test_relevance_scorer_engineering_leaders():
    """Test relevance scoring for engineering leadership."""
    score, explanation, factors = RelevanceScorer.calculate_relevance_score(
        "VP of Engineering"
    )
    assert score >= 0.85
    assert score <= 1.0


def test_relevance_scorer_non_target():
    """Test relevance scoring for non-target positions."""
    score, explanation, factors = RelevanceScorer.calculate_relevance_score(
        "Marketing Manager"
    )
    assert score <= 0.5


def test_confidence_scorer_official_sources():
    """Test confidence scoring for official sources."""
    score, explanation, factors = RelevanceScorer.calculate_confidence_score(
        source_type="official_team_page",
        has_evidence=True,
        source_quality="verified_official",
    )
    assert score >= 0.9


def test_verification_status():
    """Test verification status determination."""
    status = RelevanceScorer.determine_verification_status(
        "official_team_page", 0.9
    )
    assert status == "verified_official"

    status = RelevanceScorer.determine_verification_status("news_article", 0.75)
    assert status == "verified_credible"

    status = RelevanceScorer.determine_verification_status("unknown", 0.4)
    assert status == "conflicting"


def test_contact_repository_create(db, test_user):
    """Test contact repository create operation."""
    repo = ContactRepository(db)

    contact = repo.create(
        full_name="John Doe",
        normalized_name="john doe",
        current_title="CTO",
        professional_summary="Experienced technology leader",
    )

    assert contact.id is not None
    assert contact.full_name == "John Doe"
    assert contact.current_title == "CTO"


def test_contact_source_repository(db):
    """Test contact source repository operations."""
    contact_repo = ContactRepository(db)
    source_repo = ContactSourceRepository(db)

    # Create contact
    contact = contact_repo.create(
        full_name="Jane Smith",
        normalized_name="jane smith",
        current_title="CEO",
    )

    # Create source
    source = source_repo.create(
        contact_id=contact.id,
        source_type="company_website",
        source_url="https://example.com/about",
        source_title="About Us",
        evidence_text="Jane Smith - CEO",
        confidence_score=0.9,
    )

    assert source.id is not None
    assert source.contact_id == contact.id
    assert source.confidence_score == 0.9

    # Get sources
    sources = source_repo.get_by_contact_id(contact.id)
    assert len(sources) == 1
    assert sources[0].id == source.id


def test_company_contact_repository(db, test_user, test_company):
    """Test company-contact repository operations."""
    contact_repo = ContactRepository(db)
    company_contact_repo = CompanyContactRepository(db)

    # Create contact
    contact = contact_repo.create(
        full_name="Alice Johnson",
        normalized_name="alice johnson",
        current_title="Engineering Manager",
    )

    # Create company-contact relationship
    cc = company_contact_repo.create(
        company_id=test_company.id,
        contact_id=contact.id,
        user_id=test_user.id,
        relationship_title="Engineering Manager",
        department="Engineering",
        relevance_score=0.75,
        verification_status="verified_official",
    )

    assert cc.id is not None
    assert cc.company_id == test_company.id
    assert cc.contact_id == contact.id

    # Find existing
    existing = company_contact_repo.find_existing(
        test_company.id, contact.id, test_user.id
    )
    assert existing is not None
    assert existing.id == cc.id

    # List by company
    contacts, total = company_contact_repo.list_by_company(
        test_company.id, test_user.id
    )
    assert total == 1
    assert contacts[0].id == cc.id


def test_contact_research_run_repository(db, test_user, test_company):
    """Test contact research run repository operations."""
    repo = ContactResearchRunRepository(db)

    # Create run
    run = repo.create(
        user_id=test_user.id,
        company_id=test_company.id,
        search_parameters={"max_contacts": 20},
        status="pending",
    )

    assert run.id is not None
    assert run.status == "pending"

    # Update status
    updated_run = repo.update_status(
        run, status="completed", total_discovered=5, total_verified=3
    )

    assert updated_run.status == "completed"
    assert updated_run.total_discovered == 5
    assert updated_run.total_verified == 3
    assert updated_run.completed_at is not None

    # Get by ID
    fetched = repo.get_by_id(run.id, test_user.id)
    assert fetched is not None
    assert fetched.id == run.id

    # List runs
    runs, total = repo.list_runs(test_user.id)
    assert total >= 1


def test_contact_deduplication(db):
    """Test that contacts are properly deduplicated by normalized name."""
    repo = ContactRepository(db)

    # Create first contact
    contact1 = repo.create(
        full_name="Dr. John Smith Jr.",
        normalized_name=normalize_person_name("Dr. John Smith Jr."),
        current_title="CEO",
    )

    # Try to find similar contact
    contact2 = repo.find_by_normalized_name(
        normalize_person_name("John Smith")
    )

    assert contact2 is not None
    assert contact2.id == contact1.id


def test_multiple_company_relationships(db, test_user):
    """Test that a contact can be associated with multiple companies."""
    from app.repositories.company_repository import CompanyRepository

    contact_repo = ContactRepository(db)
    company_repo = CompanyRepository(db)
    company_contact_repo = CompanyContactRepository(db)

    # Create contact
    contact = contact_repo.create(
        full_name="Bob Williams",
        normalized_name="bob williams",
        current_title="CTO",
    )

    # Create two companies
    company1 = company_repo.create(
        user_id=test_user.id,
        name="Company One",
        normalized_name="company one",
    )

    company2 = company_repo.create(
        user_id=test_user.id,
        name="Company Two",
        normalized_name="company two",
    )

    # Associate contact with both companies
    cc1 = company_contact_repo.create(
        company_id=company1.id,
        contact_id=contact.id,
        user_id=test_user.id,
        relationship_title="Former CTO",
        relevance_score=0.8,
        verification_status="verified_official",
    )

    cc2 = company_contact_repo.create(
        company_id=company2.id,
        contact_id=contact.id,
        user_id=test_user.id,
        relationship_title="Current CTO",
        relevance_score=0.9,
        verification_status="verified_official",
    )

    assert cc1.id != cc2.id
    assert cc1.contact_id == cc2.contact_id

    # Verify relationships
    contacts1, total1 = company_contact_repo.list_by_company(
        company1.id, test_user.id
    )
    assert total1 == 1

    contacts2, total2 = company_contact_repo.list_by_company(
        company2.id, test_user.id
    )
    assert total2 == 1
