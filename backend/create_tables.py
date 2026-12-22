"""Create all database tables."""

from app.db.session import init_database, engine
from app.db.base import Base
from app.models import *  # Import all models

# Initialize database
init_database()

# Create all tables
Base.metadata.create_all(bind=engine)
print("All tables created successfully")
