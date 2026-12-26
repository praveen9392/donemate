from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "DoneMate"
    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+psycopg://donemate:donemate_password@localhost:5432/donemate"

    sarvam_api_key: str = ""
    sarvam_base_url: str = "https://api.sarvam.ai"
    sarvam_llm_model: str = "sarvam-105b"
    sarvam_stt_model: str = "saaras:v4"
    sarvam_timeout_seconds: float = 30.0

    use_mock_ai: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
