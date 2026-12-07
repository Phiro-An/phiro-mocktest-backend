"""FastAPI app: CORS, middleware, error handlers, routers."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.config import settings as default_settings
from app.errors import register_error_handlers
from app.middleware import ApiNoStoreMiddleware
from app.schemas import HealthResponse

DESCRIPTION = (
    "Mock API for Phiro's frontend take-home test: a 10,000-asset photo gallery "
    "and a 360° product viewer. Every `/api/*` endpoint accepts `?delay=<ms>`."
)


def create_app(app_settings: Settings | None = None) -> FastAPI:
    app_settings = app_settings or default_settings
    app = FastAPI(title="Phiro Mock API", version="0.1.0", description=DESCRIPTION)
    app.state.settings = app_settings

    # Added first = innermost. CORS is added last so it wraps every response, errors included.
    app.add_middleware(ApiNoStoreMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Retry-After"],
    )
    register_error_handlers(app)

    @app.get(
        "/health",
        response_model=HealthResponse,
        summary="Health check",
        description="Liveness check. No delay and no rate limit.",
        tags=["meta"],
    )
    async def health() -> HealthResponse:
        return HealthResponse(status="ok", assets_loaded=0)  # wired to data.py in the next step

    return app


app = create_app()
