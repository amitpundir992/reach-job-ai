"""Email verification service."""

from typing import Dict, Tuple

from app.core.logging import get_logger
from app.utils.email_validation import (
    check_mx_records,
    classify_email_type,
    extract_domain_from_email,
    normalize_email,
    validate_domain_exists,
    validate_email_syntax,
)

logger = get_logger(__name__)


class EmailVerificationService:
    """Service for email verification operations."""

    @staticmethod
    def verify_email(email: str, source_type: str = "unknown") -> Dict:
        """
        Verify an email address through multiple stages.
        
        Args:
            email: Email address to verify
            source_type: Type of source where email was found
            
        Returns:
            Dictionary with verification results
        """
        result = {
            "email": email,
            "normalized_email": normalize_email(email),
            "verification_status": "unverified",
            "email_type": "unknown",
            "confidence_score": 0.0,
            "verification_details": {},
            "errors": [],
        }
        
        # Stage 1: Syntax validation
        syntax_valid, syntax_error = validate_email_syntax(email)
        result["verification_details"]["syntax_valid"] = syntax_valid
        
        if not syntax_valid:
            result["verification_status"] = "invalid"
            result["errors"].append(f"Syntax validation failed: {syntax_error}")
            return result
        
        result["verification_status"] = "syntax_valid"
        result["confidence_score"] = 0.3
        
        # Extract domain
        domain = extract_domain_from_email(email)
        if not domain:
            result["verification_status"] = "invalid"
            result["errors"].append("Could not extract domain")
            return result
        
        result["verification_details"]["domain"] = domain
        
        # Stage 2: Domain existence check
        domain_exists, domain_error = validate_domain_exists(domain, timeout=5.0)
        result["verification_details"]["domain_exists"] = domain_exists
        
        if not domain_exists:
            result["verification_status"] = "verification_failed"
            result["errors"].append(f"Domain validation failed: {domain_error}")
            # Don't return yet, continue with classification
        else:
            result["verification_status"] = "domain_valid"
            result["confidence_score"] = 0.5
        
        # Stage 3: MX record check
        has_mx, mx_error, mx_hosts = check_mx_records(domain, timeout=5.0)
        result["verification_details"]["has_mx_records"] = has_mx
        result["verification_details"]["mx_hosts"] = mx_hosts
        
        if not has_mx:
            result["errors"].append(f"MX check failed: {mx_error}")
            # Don't mark as invalid - domain might still be valid
        else:
            # MX records exist - good indicator but doesn't prove mailbox exists
            result["confidence_score"] = 0.6
        
        # Stage 4: Email type classification
        email_type = classify_email_type(email, domain)
        result["email_type"] = email_type
        result["verification_details"]["email_type"] = email_type
        
        # Adjust confidence based on email type
        if email_type == "business":
            result["confidence_score"] += 0.1
        elif email_type == "generic_business":
            result["confidence_score"] += 0.05
        elif email_type == "personal":
            result["confidence_score"] -= 0.1
        
        # Stage 5: Source-based confidence adjustment
        if source_type in ["official_website", "company_contact_page", "about_page"]:
            result["verification_status"] = "publicly_published"
            result["confidence_score"] = min(1.0, result["confidence_score"] + 0.2)
        
        # Cap confidence score
        result["confidence_score"] = max(0.0, min(1.0, result["confidence_score"]))
        
        return result

    @staticmethod
    def bulk_verify_emails(emails: list[str]) -> Dict[str, Dict]:
        """
        Verify multiple email addresses.
        
        Args:
            emails: List of email addresses
            
        Returns:
            Dictionary mapping email to verification result
        """
        results = {}
        for email in emails:
            try:
                results[email] = EmailVerificationService.verify_email(email)
            except Exception as e:
                logger.error(f"Error verifying email {email}: {e}")
                results[email] = {
                    "email": email,
                    "verification_status": "verification_failed",
                    "errors": [str(e)],
                }
        
        return results
