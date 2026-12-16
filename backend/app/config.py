from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

INSECURE_DEFAULT_KEY = "change-me-to-a-long-random-string"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "mysql+pymysql://skillcv:change-me@127.0.0.1:3306/skillcv?charset=utf8mb4"
    secret_key: str = INSECURE_DEFAULT_KEY
    upload_dir: Path = Path("./uploads")
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    cookie_secure: bool = False
    cookie_name: str = "skillcv_session"
    session_days: int = 7

    # AI provider (Anthropic Messages API). The key lives ONLY in the backend environment.
    anthropic_api_key: str = ""
    ai_model: str = "claude-sonnet-5-5"
    ai_timeout_seconds: int = 60
    ai_requests_per_hour: int = 40  # per user, in-memory limiter

    max_document_bytes: int = 10 * 1024 * 1024
    max_resume_upload_bytes: int = 5 * 1024 * 1024

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
