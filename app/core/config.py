
import os


# Application configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./database.db"
)
