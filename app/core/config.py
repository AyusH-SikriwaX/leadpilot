
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):

    # Database configuration
    database_url: str

    # Authentication configuration
    secret_key: str

    # Redis configuration
    redis_url: str = "redis://localhost:6379/0"
    redis_result_backend_url: str = "redis://localhost:6379/1"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
