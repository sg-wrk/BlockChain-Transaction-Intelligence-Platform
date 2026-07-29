from functools import lru_cache
import os
from typing import Any, Dict, List

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # App
    allowed_origins: str = "http://localhost:3000"

    # Data and storage
    database_url: str = "postgresql://postgres:postgres@postgres:5432/bti"
    warehouse_mode: str = "postgres"
    redis_url: str = ""

    # Fabric
    fabric_gateway_url: str = "http://fabric-gateway:3001"
    # When False (default) the app never touches the Fabric gateway and reads
    # records straight from the seed data (fast local/demo mode). When True it
    # attempts a live Fabric read first and falls back to seed data if the
    # gateway is unreachable or times out.
    fabric_enabled: bool = False
    # Per-call timeout (seconds) for Fabric gateway reads (health/fetch). Kept
    # short so an unreachable gateway fails fast and falls back to seed data.
    fabric_timeout_seconds: float = 3.0

    # AI and narrative
    ai_mode: str = "gemini_flash"
    gemini_api_key: str = ""
    # Gemini model id used for narrative generation. Defaults to the rolling
    # "latest flash" alias so the app keeps working as Google retires specific
    # dated/legacy model ids (e.g. gemini-2.5-flash became unavailable to new
    # API keys). Override via GEMINI_MODEL / AI_MODEL in the environment.
    ai_model: str = Field(
        default="gemini-flash-latest",
        validation_alias=AliasChoices("GEMINI_MODEL", "AI_MODEL", "ai_model"),
    )
    narrative_cache_ttl_seconds: int = 3600

    # Encryption
    field_encryption_key: str = ""
    field_encryption_passphrase: str = "bti-demo-local-passphrase"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("warehouse_mode", mode="before")
    @classmethod
    def normalize_warehouse_mode(cls, value: str) -> str:
        return value.lower().strip()

    @field_validator("gemini_api_key", mode="before")
    @classmethod
    def resolve_gemini_api_key(cls, value: str | None) -> str:
        # Accept either GEMINI_API_KEY or GOOGLE_API_KEY in local environments.
        candidate = str(value or "").strip()
        if candidate:
            return candidate
        return os.getenv("GOOGLE_API_KEY", "").strip()

    @field_validator("ai_model", mode="before")
    @classmethod
    def resolve_ai_model(cls, value: str | None) -> str:
        # Normalise and fall back to the rolling latest-flash alias if unset.
        candidate = str(value or "").strip()
        return candidate or "gemini-flash-latest"

    @property
    def allowed_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    def get_ai_config(self) -> Dict[str, Any]:
        """Return AI provider configuration for API responses.

        This configuration is sent to the frontend so it can dynamically
        display AI status without hardcoding model names or provider strings.

        The ``enabled`` flag is True only when the configured provider is both
        selected (``ai_mode == "gemini_flash"``) and usable (an API key is
        present). ``status`` gives the frontend a precise reason so it never
        defaults to "disabled" for a healthy, configured provider.
        """
        has_key = bool(self.gemini_api_key)
        mode_ok = self.ai_mode == "gemini_flash"
        enabled = mode_ok and has_key

        if enabled:
            status = "available"
        elif not mode_ok:
            status = "disabled"  # intentionally turned off via configuration
        else:
            status = "missing_api_key"  # provider selected but no credentials

        return {
            "provider": "Google Gemini",
            "model": self.ai_model,
            "enabled": enabled,
            "status": status,
            "mode": self.ai_mode,
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
