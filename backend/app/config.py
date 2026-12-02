"""Application configuration loaded from environment variables."""

import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent


class Settings(BaseSettings):
    """Centralized settings for the ResumeX backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "HireSphere"
    APP_ENV: str = "development"
    DEBUG: bool = False

    # Security: always supply via environment / .env in production.
    # Falls back to an ephemeral cryptographic secret if unset.
    JWT_SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # Database: SQLite locally, PostgreSQL-compatible SQLAlchemy URL
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'resumex.db').as_posix()}"

    # Uploads
    MAX_UPLOAD_SIZE_MB: int = 10
    UPLOAD_DIR: str = str(BACKEND_DIR / "uploads")

    # CORS
    CORS_ORIGINS: str = (
        "http://localhost:8000,http://127.0.0.1:8000,"
        "http://localhost:5500,http://127.0.0.1:5500"
    )

    # Matching Engine Weights
    WEIGHT_REQUIRED_SKILLS: float = 0.60
    WEIGHT_PREFERRED_SKILLS: float = 0.15
    WEIGHT_TFIDF_SIMILARITY: float = 0.25

    @field_validator("UPLOAD_DIR")
    @classmethod
    def resolve_upload_dir(cls, value: str) -> str:
        path = Path(value)
        if not path.is_absolute():
            path = BACKEND_DIR / path
        path.mkdir(parents=True, exist_ok=True)
        return str(path.resolve())

    @property
    def max_upload_size_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def matching_weights(self) -> dict[str, float]:
        total = (
            self.WEIGHT_REQUIRED_SKILLS
            + self.WEIGHT_PREFERRED_SKILLS
            + self.WEIGHT_TFIDF_SIMILARITY
        )
        if total <= 0:
            return {"required": 0.60, "preferred": 0.15, "tfidf": 0.25}
        return {
            "required": self.WEIGHT_REQUIRED_SKILLS / total,
            "preferred": self.WEIGHT_PREFERRED_SKILLS / total,
            "tfidf": self.WEIGHT_TFIDF_SIMILARITY / total,
        }


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
