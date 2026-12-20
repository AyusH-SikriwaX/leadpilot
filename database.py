
from app.database.base import Base
from app.database.session import engine, SessionLocal, get_db


# Compatibility layer for existing imports.
# This file will be removed after the application
# is fully migrated to the modular structure.
