"""Email validation and normalization utilities."""

import re
import socket
from typing import Optional, Tuple
import dns.resolver
import dns.exception

from app.core.logging import get_logger

logger = get_logger(__name__)

# Email regex pattern (RFC 5322 simplified)
EMAIL_PATTERN = re.compile(
    r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
)


def normalize_email(email: str) -> str:
    """
    Normalize an email address to lowercase.
    
    Args:
        email: Email address
        
    Returns:
        Normalized email address
    """
    return email.lower().strip()


def validate_email_syntax(email: str) -> Tuple[bool, Optional[str]]:
    """
    Validate email address syntax.
    
    Args:
        email: Email address to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    if not email:
        return False, "Email is required"
    
    email = email.strip()
    
    if len(email) > 254:
        return False, "Email is too long (max 254 characters)"
    
    if not EMAIL_PATTERN.match(email):
        return False, "Invalid email format"
    
    # Check for valid local and domain parts
    try:
        local, domain = email.rsplit('@', 1)
        
        if len(local) > 64:
            return False, "Local part is too long (max 64 characters)"
        
        if len(domain) < 3:
            return False, "Domain is too short"
        
        # Check for consecutive dots
        if '..' in email:
            return False, "Email contains consecutive dots"
        
        # Check local part doesn't start or end with dot
        if local.startswith('.') or local.endswith('.'):
            return False, "Local part cannot start or end with a dot"
        
        return True, None
        
    except ValueError:
        return False, "Invalid email format"


def validate_domain_exists(domain: str, timeout: float = 5.0) -> Tuple[bool, Optional[str]]:
    """
    Validate that a domain exists (has DNS records).
    
    Args:
        domain: Domain name to validate
        timeout: DNS query timeout in seconds
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        # Configure resolver with timeout
        resolver = dns.resolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        
        # Try to resolve A or AAAA records
        try:
            resolver.resolve(domain, 'A')
            return True, None
        except dns.resolver.NoAnswer:
            # Try AAAA
            try:
                resolver.resolve(domain, 'AAAA')
                return True, None
            except dns.resolver.NoAnswer:
                return False, "Domain has no A or AAAA records"
                
    except dns.resolver.NXDOMAIN:
        return False, "Domain does not exist"
    except dns.resolver.NoNameservers:
        return False, "No nameservers available for domain"
    except dns.exception.Timeout:
        return False, "DNS query timed out"
    except Exception as e:
        logger.error(f"Domain validation error for {domain}: {e}")
        return False, f"Domain validation failed: {str(e)}"


def check_mx_records(domain: str, timeout: float = 5.0) -> Tuple[bool, Optional[str], Optional[list]]:
    """
    Check if domain has MX records (indicates email capability).
    
    Important: MX records only indicate the domain can receive email,
    not that a specific mailbox exists.
    
    Args:
        domain: Domain name to check
        timeout: DNS query timeout in seconds
        
    Returns:
        Tuple of (has_mx, error_message, mx_hosts)
    """
    try:
        # Configure resolver with timeout
        resolver = dns.resolver.Resolver()
        resolver.timeout = timeout
        resolver.lifetime = timeout
        
        # Query MX records
        try:
            mx_records = resolver.resolve(domain, 'MX')
            mx_hosts = [str(r.exchange) for r in mx_records]
            return True, None, mx_hosts
        except dns.resolver.NoAnswer:
            return False, "Domain has no MX records", None
            
    except dns.resolver.NXDOMAIN:
        return False, "Domain does not exist", None
    except dns.resolver.NoNameservers:
        return False, "No nameservers available for domain", None
    except dns.exception.Timeout:
        return False, "DNS query timed out", None
    except Exception as e:
        logger.error(f"MX record check error for {domain}: {e}")
        return False, f"MX check failed: {str(e)}", None


def classify_email_type(email: str, domain: str) -> str:
    """
    Classify email type based on address and domain.
    
    Args:
        email: Full email address
        domain: Email domain
        
    Returns:
        Email type: 'business', 'generic_business', 'personal', or 'unknown'
    """
    local_part = email.split('@')[0].lower()
    
    # Generic business addresses
    generic_prefixes = {
        'info', 'contact', 'support', 'sales', 'admin', 'hello',
        'help', 'mail', 'office', 'general', 'team', 'careers',
        'jobs', 'recruitment', 'hr', 'press', 'media', 'marketing'
    }
    
    if local_part in generic_prefixes:
        return 'generic_business'
    
    # Personal email providers
    personal_domains = {
        'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com',
        'icloud.com', 'me.com', 'aol.com', 'protonmail.com',
        'mail.com', 'gmx.com', 'yandex.com', 'mail.ru'
    }
    
    if domain.lower() in personal_domains:
        return 'personal'
    
    # If it looks like a person's name (contains letters, possibly dots/dashes)
    # and not from a personal provider, consider it business
    if re.match(r'^[a-z]+[a-z.-]*[a-z]+$', local_part) and ('.' in local_part or '-' in local_part):
        return 'business'
    
    # First.Last pattern suggests business
    if re.match(r'^[a-z]+[\.-][a-z]+$', local_part):
        return 'business'
    
    return 'unknown'


def extract_domain_from_email(email: str) -> Optional[str]:
    """
    Extract domain from email address.
    
    Args:
        email: Email address
        
    Returns:
        Domain or None if invalid
    """
    try:
        return email.rsplit('@', 1)[1].lower()
    except (ValueError, IndexError):
        return None
