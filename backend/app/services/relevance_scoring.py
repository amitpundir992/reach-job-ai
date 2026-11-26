"""Relevance scoring service for contact quality assessment."""

import re
from typing import Any, Dict, Tuple

from app.core.logging import get_logger

logger = get_logger(__name__)


class RelevanceScorer:
    """Service for scoring contact relevance and confidence."""

    # Target positions with weights
    TARGET_POSITIONS = {
        # Founders and C-Suite (highest relevance)
        "founder": 1.0,
        "co-founder": 1.0,
        "cofounder": 1.0,
        "ceo": 1.0,
        "chief executive officer": 1.0,
        "cto": 0.95,
        "chief technology officer": 0.95,
        "chief technical officer": 0.95,
        # Engineering Leadership
        "vp of engineering": 0.9,
        "vp engineering": 0.9,
        "vice president of engineering": 0.9,
        "head of engineering": 0.9,
        "director of engineering": 0.85,
        "engineering director": 0.85,
        "technical director": 0.85,
        "engineering manager": 0.75,
        "engineering lead": 0.70,
        # Talent and Hiring
        "talent acquisition manager": 0.80,
        "head of talent": 0.80,
        "talent partner": 0.75,
        "technical recruiter": 0.70,
        "recruiter": 0.65,
        "hiring manager": 0.70,
        # Other relevant roles
        "head of people": 0.75,
        "people operations": 0.70,
        "hr manager": 0.60,
    }

    # Engineering-related keywords
    ENGINEERING_KEYWORDS = [
        "engineer",
        "engineering",
        "technical",
        "technology",
        "software",
        "development",
        "developer",
        "architecture",
        "platform",
        "infrastructure",
    ]

    @classmethod
    def calculate_relevance_score(
        cls, title: str, department: str = None
    ) -> Tuple[float, str, Dict[str, Any]]:
        """
        Calculate relevance score for a contact.

        Args:
            title: Job title
            department: Department (optional)

        Returns:
            Tuple of (score, explanation, factors)
        """
        factors = {}
        score = 0.0
        explanations = []

        # Normalize title
        normalized_title = title.lower().strip()

        # Check for exact or partial position matches
        position_score = 0.0
        matched_position = None

        for position, weight in cls.TARGET_POSITIONS.items():
            if position in normalized_title:
                if weight > position_score:
                    position_score = weight
                    matched_position = position

        if matched_position:
            score = position_score
            factors["position_match"] = matched_position
            factors["position_weight"] = position_score
            explanations.append(f"Title matches target position: {matched_position}")
        else:
            # Check for engineering-related keywords
            engineering_score = 0.0
            matched_keywords = []

            for keyword in cls.ENGINEERING_KEYWORDS:
                if keyword in normalized_title:
                    engineering_score += 0.1
                    matched_keywords.append(keyword)

            engineering_score = min(engineering_score, 0.5)

            if matched_keywords:
                score = engineering_score
                factors["engineering_keywords"] = matched_keywords
                explanations.append(
                    f"Title contains engineering keywords: {', '.join(matched_keywords)}"
                )
            else:
                score = 0.3  # Default minimum score
                explanations.append("Title does not match target positions")

        # Department boost
        if department:
            normalized_dept = department.lower()
            if any(
                keyword in normalized_dept
                for keyword in ["engineering", "technical", "technology", "product"]
            ):
                score = min(score + 0.1, 1.0)
                factors["department_boost"] = True
                explanations.append(f"Relevant department: {department}")

        # Ensure score is in valid range
        score = max(0.0, min(1.0, score))

        factors["final_score"] = score
        explanation = " | ".join(explanations)

        return score, explanation, factors

    @classmethod
    def calculate_confidence_score(
        cls,
        source_type: str,
        has_evidence: bool,
        source_quality: str = "unknown",
    ) -> Tuple[float, str, Dict[str, Any]]:
        """
        Calculate confidence score for contact information.

        Args:
            source_type: Type of source (e.g., "company_website", "linkedin")
            has_evidence: Whether evidence text is available
            source_quality: Quality of the source ("official", "credible", "unknown")

        Returns:
            Tuple of (score, explanation, factors)
        """
        factors = {}
        score = 0.5  # Base score
        explanations = []

        # Source type scoring
        source_scores = {
            "company_website": 0.8,
            "official_about_page": 0.9,
            "official_team_page": 0.9,
            "official_leadership_page": 0.95,
            "press_release": 0.75,
            "news_article": 0.70,
            "linkedin": 0.80,
            "github": 0.60,
            "unknown": 0.4,
        }

        base_score = source_scores.get(source_type, 0.5)
        score = base_score
        factors["source_type"] = source_type
        factors["base_score"] = base_score
        explanations.append(f"Source type: {source_type}")

        # Source quality modifier
        quality_modifiers = {
            "official": 1.1,
            "verified_official": 1.15,
            "credible": 1.0,
            "unknown": 0.9,
        }

        quality_mod = quality_modifiers.get(source_quality, 1.0)
        score *= quality_mod
        factors["quality_modifier"] = quality_mod

        if source_quality != "unknown":
            explanations.append(f"Source quality: {source_quality}")

        # Evidence boost
        if has_evidence:
            score = min(score + 0.05, 1.0)
            factors["has_evidence"] = True
            explanations.append("Evidence text available")

        # Ensure score is in valid range
        score = max(0.0, min(1.0, score))

        factors["final_score"] = score
        explanation = " | ".join(explanations)

        return score, explanation, factors

    @classmethod
    def determine_verification_status(
        cls, source_type: str, confidence_score: float
    ) -> str:
        """
        Determine verification status based on source and confidence.

        Args:
            source_type: Type of source
            confidence_score: Confidence score

        Returns:
            Verification status
        """
        official_sources = [
            "company_website",
            "official_about_page",
            "official_team_page",
            "official_leadership_page",
        ]

        if source_type in official_sources and confidence_score >= 0.8:
            return "verified_official"

        if confidence_score >= 0.7:
            return "verified_credible"

        if confidence_score < 0.5:
            return "conflicting"

        return "unverified"
