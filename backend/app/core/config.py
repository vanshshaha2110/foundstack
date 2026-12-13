import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Dict, Any

# Auto-load .env if present
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if env_path.exists():
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
    except ImportError:
        # Simple manual fallback parser
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if k not in os.environ:
                        os.environ[k] = v


@dataclass
class Settings:
    """Application settings loaded from environment variables with safe defaults."""

    app_name: str = "FoundStack API"
    version: str = "1.0.0"
    env: str = field(default_factory=lambda: os.getenv("FOUNDSTACK_ENV", "development"))
    secret_key: str = field(
        default_factory=lambda: os.getenv(
            "SECRET_KEY", "foundstack-dev-secret-key-replace-in-production-9f8e7d6c5b4a3210"
        )
    )
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    )
    database_url: str = field(
        default_factory=lambda: os.getenv("DATABASE_URL", "sqlite:///./foundstack.db")
    )
    default_llm_provider: str = field(
        default_factory=lambda: os.getenv("DEFAULT_LLM_PROVIDER", "auto")
    )
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
    openai_embedding_model: str = field(
        default_factory=lambda: os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")
    )
    gemini_api_key: str = field(
        default_factory=lambda: os.getenv("GEMINI_API_KEY", os.getenv("GOOGLE_API_KEY", ""))
    )
    gemini_model: str = field(default_factory=lambda: os.getenv("GEMINI_MODEL", "gemini-3.6-flash"))
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    anthropic_model: str = field(
        default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    )

    max_meeting_participants: int = field(
        default_factory=lambda: int(os.getenv("MAX_MEETING_PARTICIPANTS", "6"))
    )
    max_meeting_rounds: int = field(
        default_factory=lambda: int(os.getenv("MAX_MEETING_ROUNDS", "3"))
    )
    agent_timeout_seconds: int = field(
        default_factory=lambda: int(os.getenv("AGENT_TIMEOUT_SECONDS", "30"))
    )
    agent_max_retries: int = field(
        default_factory=lambda: int(os.getenv("AGENT_MAX_RETRIES", "2"))
    )
    max_upload_size_bytes: int = field(
        default_factory=lambda: int(os.getenv("MAX_UPLOAD_SIZE_BYTES", str(10 * 1024 * 1024)))
    )
    rate_limit_requests_per_minute: int = field(
        default_factory=lambda: int(os.getenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "180"))
    )

    def get_active_provider_info(self) -> Dict[str, Any]:
        """Return transparent, honest status of LLM & Database configuration without leaking secrets."""
        has_openai = bool(self.openai_api_key and self.openai_api_key.strip())
        has_gemini = bool(self.gemini_api_key and self.gemini_api_key.strip())
        has_anthropic = bool(self.anthropic_api_key and self.anthropic_api_key.strip())

        if self.default_llm_provider == "openai" and has_openai:
            active_provider = "openai"
            active_model = self.openai_model
            is_external = True
        elif self.default_llm_provider == "gemini" and has_gemini:
            active_provider = "gemini"
            active_model = self.gemini_model
            is_external = True
        elif self.default_llm_provider == "anthropic" and has_anthropic:
            active_provider = "anthropic"
            active_model = self.anthropic_model
            is_external = True
        elif self.default_llm_provider == "auto":
            if has_openai:
                active_provider = "openai"
                active_model = self.openai_model
                is_external = True
            elif has_gemini:
                active_provider = "gemini"
                active_model = self.gemini_model
                is_external = True
            elif has_anthropic:
                active_provider = "anthropic"
                active_model = self.anthropic_model
                is_external = True
            else:
                active_provider = "deterministic-analytical-engine"
                active_model = "foundstack-analytical-v1"
                is_external = False
        else:
            active_provider = "deterministic-analytical-engine"
            active_model = "foundstack-analytical-v1"
            is_external = False

        db_dialect = (
            "postgresql"
            if self.database_url.startswith("postgres")
            else "sqlite-local-fallback"
        )

        return {
            "active_provider": active_provider,
            "active_model": active_model,
            "is_external_llm_configured": is_external,
            "configured_providers": {
                "openai": has_openai,
                "gemini": has_gemini,
                "anthropic": has_anthropic,
                "deterministic_analytical_engine": True,
            },
            "database_dialect": db_dialect,
            "pgvector_native_enabled": db_dialect == "postgresql",
            "max_meeting_participants": self.max_meeting_participants,
            "max_meeting_rounds": self.max_meeting_rounds,
            "notice": (
                "External LLM API active."
                if is_external
                else "No external LLM API key configured in environment; using FoundStack Deterministic Analytical Engine with real startup constraints, RAG retrieval, and deterministic Budget/Timeline tools. Configure OPENAI_API_KEY, GEMINI_API_KEY, or ANTHROPIC_API_KEY in Settings or .env to enable live external LLM inference."
            ),
        }


settings = Settings()
