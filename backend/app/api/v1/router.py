"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    companies,
    contact_research,
    contacts,
    discovery,
    emails,
    health,
    job_matches,
    resumes,
    resume_optimizations,
)

api_router = APIRouter()

# Register endpoint routers
api_router.include_router(health.router, tags=["health"])
api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(discovery.router, prefix="/discovery", tags=["discovery"])
api_router.include_router(companies.router, prefix="/companies", tags=["companies"])
api_router.include_router(contacts.router, prefix="/contacts", tags=["contacts"])
api_router.include_router(contact_research.router, prefix="/contact-research", tags=["contact-research"])
api_router.include_router(emails.router, prefix="/emails", tags=["emails"])
api_router.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
api_router.include_router(job_matches.router, prefix="/job-matches", tags=["job-matches"])
api_router.include_router(
    resume_optimizations.router, prefix="/resume-optimizations", tags=["resume-optimizations"]
)
