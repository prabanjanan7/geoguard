"""FastAPI application factory.

Run locally with ``uvicorn backend.main:app --reload`` from the repository root.
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend import __version__
from backend.api.routes import router
from backend.config import Settings, get_settings

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build the API application.

    Args:
        settings: Optional settings override, used by tests.

    Returns:
        Configured FastAPI app.
    """
    settings = settings or get_settings()
    is_prod = settings.app_env == "production"
    app = FastAPI(
        title="Disaster Assessment API",
        version=__version__,
        # Interactive docs are useful in dev but widen the public surface in prod.
        docs_url=None if is_prod else "/docs",
        redoc_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Firebase-AppCheck"],
    )

    @app.exception_handler(Exception)
    async def _generic_error(request: Request, exc: Exception) -> JSONResponse:
        # Log details server-side; never leak stack traces to clients.
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "Internal error"})

    app.include_router(router)
    # Routes depend on get_settings; bind them to the settings this app was built with.
    app.dependency_overrides[get_settings] = lambda: settings
    return app


app = create_app()
