"""
config.py — Central application configuration.

All sensitive values are read from environment variables.
Never hardcode API keys or database credentials here.
"""

import os
from functools import lru_cache
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "EnterpriseOps AI"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    secret_key: str = "change-me-in-production-use-a-long-random-string"

    # ── Database ─────────────────────────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://enterpriseops:enterpriseops@localhost:5432/enterpriseops_db"
    database_pool_size: int = 10
    database_max_overflow: int = 20

    # Sync URL is used by Alembic and synchronous operations
    @property
    def sync_database_url(self) -> str:
        return self.database_url.replace("+asyncpg", "")

    # ── NVIDIA AI Provider ─────────────────────────────────────────────────
    nvidia_api_key: Optional[str] = None
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    nvidia_llm_model: str = "nvidia/nemotron-3-super-120b-a12b"
    nvidia_embedding_model: str = "nvidia/nemotron-3.5-embed-1b"

    # ── Provider & Mode Helpers ──────────────────────────────────────────────
    @property
    def effective_embedding_api_key(self) -> Optional[str]:
        return self.nvidia_api_key

    @property
    def effective_embedding_base_url(self) -> str:
        return self.nvidia_base_url

    @property
    def execution_mode(self) -> str:
        return "Enterprise Cloud"

    @property
    def provider_name(self) -> str:
        return "NVIDIA NIM"

    # ── RAG ──────────────────────────────────────────────────────────────────
    chunk_size: int = 1000
    chunk_overlap: int = 200
    retrieval_top_k: int = 5
    embedding_dimensions: int = 2048

    # ── Guardrails ───────────────────────────────────────────────────────────
    max_input_length: int = 4000
    max_context_tokens: int = 8000
    allowed_sql_operations: list[str] = ["SELECT"]
    blocked_patterns: list[str] = [
        "DROP", "DELETE", "TRUNCATE", "INSERT", "UPDATE", "ALTER",
        "CREATE", "EXEC", "EXECUTE", "UNION", "--", "/*", "*/",
    ]

    # ── Evaluation ───────────────────────────────────────────────────────────
    evaluation_dataset_path: str = "data/evaluation_dataset.json"

    # ── Monitoring ───────────────────────────────────────────────────────────
    enable_cost_tracking: bool = True
    # Approximate costs per 1k tokens (USD) — update as pricing changes
    cost_per_1k_input_tokens: float = 0.00015    # gpt-4o-mini input
    cost_per_1k_output_tokens: float = 0.0006    # gpt-4o-mini output

    # ── CORS ─────────────────────────────────────────────────────────────────
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:80",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ]

    # ── Azure Storage (for document uploads) ─────────────────────────────────
    azure_storage_connection_string: Optional[str] = None
    azure_storage_container: str = "enterpriseops-docs"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()


settings = get_settings()
