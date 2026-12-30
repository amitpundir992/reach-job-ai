"""Database base class and model registry."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


# Import all models here for Alembic auto-generation
from app.models.user import RefreshToken, User, UserSettings  # noqa: F401, E402
from app.models.company import Company, CompanySource, DiscoveryRun, DiscoveryRunItem  # noqa: F401, E402
from app.models.contact import CompanyContact, Contact, ContactResearchRun, ContactSource  # noqa: F401, E402
from app.models.email import EmailAddress, EmailSource  # noqa: F401, E402
from app.models.resume import Resume  # noqa: F401, E402
from app.models.resume_analysis import ResumeAnalysis  # noqa: F401, E402
from app.models.resume_optimization import ResumeOptimization  # noqa: F401, E402
from app.models.email_draft import EmailDraft  # noqa: F401, E402
