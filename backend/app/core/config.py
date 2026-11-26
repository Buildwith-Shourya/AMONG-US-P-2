"""Application configuration loaded from environment variables."""

from dataclasses import dataclass
import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    """Centralized runtime settings."""

    APP_NAME: str = os.getenv("APP_NAME", "Resume Builder & ATS Checker API")
    ENV: str = os.getenv("ENV", "development")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "*")

    MONGODB_URI: str = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    MONGODB_DB_NAME: str = os.getenv("MONGODB_DB_NAME", "resume_ats_db")
    DB_MODE: str = os.getenv("DB_MODE", "auto").strip().lower()
    ALLOW_IN_MEMORY_FALLBACK: bool = _parse_bool(os.getenv("ALLOW_IN_MEMORY_FALLBACK"), True)
    LOCAL_DB_FILE: str = os.getenv("LOCAL_DB_FILE", "data/local_db.json").strip()

    JWT_SECRET: str = os.getenv("JWT_SECRET", "hackathon-resume-ats-dev-secret-change-in-prod")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "auto").strip().lower()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    @property
    def cors_origins_list(self) -> list[str]:
        raw = self.CORS_ORIGINS.strip()
        if not raw or raw == "*":
            return ["*"]
        return [origin.strip() for origin in raw.split(",") if origin.strip()]

    @property
    def active_ai_provider(self) -> str:
        """Determine which AI provider is active based on configuration and keys."""
        if self.AI_PROVIDER == "none":
            return "rule_based"
        if self.AI_PROVIDER == "gemini":
            return "gemini" if self.GEMINI_API_KEY else "rule_based"
        if self.AI_PROVIDER == "openai":
            return "openai" if self.OPENAI_API_KEY else "rule_based"
        # auto mode
        if self.GEMINI_API_KEY:
            return "gemini"
        if self.OPENAI_API_KEY:
            return "openai"
        return "rule_based"


settings = Settings()
