"""Dependency-free routes: health and public configuration.

``/health`` must stay instant and import nothing heavy: the frontend pings it to
wake the Render free instance, and a slow handler lengthens the cold start.
"""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend import __version__
from backend.config import Settings, get_settings, public_config

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    """Report liveness without touching any dependency.

    Returns:
        Status and API version.
    """
    return {"status": "ok", "version": __version__}


@router.get("/config")
def config(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, object]:
    """Expose non-secret configuration to the frontend.

    Args:
        settings: Injected application settings.

    Returns:
        Public limits and model identifiers.
    """
    return public_config(settings)
