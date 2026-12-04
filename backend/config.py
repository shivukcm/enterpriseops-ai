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

    # ── AI Providers (OpenAI, Azure, Groq, DeepSeek, OpenRouter, Gemini, Ollama) ──
    openai_api_key: Optional[str] = None
    openai_base_url: Optional[str] = None      # e.g. http://localhost:11434/v1, https://api.groq.com/openai/v1, https://api.deepseek.com/v1
    openai_model: str = "gpt-4o-mini"          # default chat model
    openai_embedding_model: str = "text-embedding-3-small"

    # Separate Embedding Provider (allows pairing e.g. Groq/DeepSeek with OpenAI/Ollama embeddings)
    embedding_api_key: Optional[str] = None
    embedding_base_url: Optional[str] = None

    # Azure OpenAI (optional — used when openai_api_type == "azure")
    openai_api_type: str = "openai"            # "openai" or "azure"
    azure_openai_endpoint: Optional[str] = None
    azure_openai_api_version: str = "2024-02-01"
    azure_openai_deployment_name: Optional[str] = None
    azure_openai_embedding_deployment: Optional[str] = None

    # ── Provider & Mode Helpers ──────────────────────────────────────────────
    @property
    def effective_embedding_api_key(self) -> Optional[str]:
        return self.embedding_api_key or self.openai_api_key

    @property
    def effective_embedding_base_url(self) -> Optional[str]:
        return self.embedding_base_url if self.embedding_base_url is not None else self.openai_base_url

    @property
    def execution_mode(self) -> str:
        return "Enterprise Cloud"

    @property
    def provider_name(self) -> str:
        if self.openai_api_type == "azure":
            return "Azure OpenAI Enterprise"
        url = (self.openai_base_url or "").lower()
        if not url:
            return "OpenAI Enterprise Cloud"
        if "groq.com" in url:
            return "Groq Enterprise Cloud"
        if "deepseek.com" in url:
            return "DeepSeek Enterprise Cloud"
        if "openrouter.ai" in url:
            return "OpenRouter Enterprise"
        if "together.xyz" in url:
            return "Together AI Cloud"
        if "generativelanguage.googleapis.com" in url:
            return "Google Cloud Gemini"
        if "mistral.ai" in url:
            return "Mistral Enterprise Cloud"
        return "OpenAI-Compatible Enterprise Cloud"

    # ── RAG ──────────────────────────────────────────────────────────────────
    chunk_size: int = 1000
    chunk_overlap: int = 200
    retrieval_top_k: int = 5
    embedding_dimensions: int = 1536          # 1536 for OpenAI, 768 for nomic-embed-text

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
