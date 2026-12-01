"""Runtime settings loaded from environment variables.

All configuration lives here so no module reads ``os.environ`` directly. Secrets
are never given defaults; anything the public may see is exposed through
:func:`public_config`.
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings.

    Attributes:
        app_env: Deployment environment. Debug App Check tokens are only
            honoured outside ``production``.
        allowed_origins: Exact origins allowed by CORS (Firebase Hosting URLs).
        gemini_model_primary: Gemini model ID for agents.
        gemini_model_fallback: Model used when the primary is rate limited.
        gemini_api_key: Secret; read from env only.
        max_body_bytes: Request body cap enforced by the API.
        max_detections_per_job: Upper bound on detections accepted per job.
        max_aoi_km2: Largest area of interest accepted.
        llm_calls_per_job: LLM call budget per job (one per agent).
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: Literal["development", "ci", "production"] = "development"
    allowed_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    gemini_model_primary: str = "gemini-3.8-flash"
    gemini_model_fallback: str = "gemini-3.5-flash-lite"
    gemini_api_key: str | None = None
    max_body_bytes: int = Field(default=2_000_000, gt=0)
    max_detections_per_job: int = Field(default=5_000, gt=0)
    max_aoi_km2: float = Field(default=100.0, gt=0)
    llm_calls_per_job: int = Field(default=5, ge=0)


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance.

    Returns:
        Cached :class:`Settings` built from the environment.
    """
    return Settings()


def public_config(settings: Settings) -> dict[str, object]:
    """Return settings that are safe to show to any client.

    Args:
        settings: Application settings.

    Returns:
        Non-secret limits and model identifiers.
    """
    return {
        "app_env": settings.app_env,
        "llm_models": [settings.gemini_model_primary, settings.gemini_model_fallback],
        "llm_configured": settings.gemini_api_key is not None,
        "max_body_bytes": settings.max_body_bytes,
        "max_detections_per_job": settings.max_detections_per_job,
        "max_aoi_km2": settings.max_aoi_km2,
    }
