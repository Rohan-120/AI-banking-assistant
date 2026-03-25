from __future__ import annotations

from decimal import Decimal
from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    app_name: str = "AI-Powered Banking Assistant"
    app_version: str = "1.0.0"
    secret_key: str = "change-this-in-production"
    access_token_expire_minutes: int = 120
    algorithm: str = "HS256"
    database_url: str = "mysql+pymysql://root:password@localhost:3306/banking_assistant"
    log_level: str = "INFO"
    cors_origins: list[str] | str = ["*"]
    rag_docs_path: Path = BASE_DIR / "rag" / "docs"
    rag_index_path: Path = BASE_DIR / "rag" / "faiss_index"
    rag_chunk_size: int = 700
    rag_chunk_overlap: int = 100
    rag_top_k: int = 4
    rag_embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    fraud_alert_threshold: Decimal = Decimal("50000.00")
    email_alerts_enabled: bool = False
    sms_alerts_enabled: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value: list[str] | str) -> list[str]:
        if isinstance(value, list):
            return value
        return [origin.strip() for origin in value.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
