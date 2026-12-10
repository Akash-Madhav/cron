"""FastAPI application factory, lifecycle management, and middleware."""

from contextlib import asynccontextmanager
import logging
import threading
import time
import uuid

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import Settings
from app.core.logging import configure_logging
from app.models.schemas import ServiceInfoResponse

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    cfg = settings or Settings.from_env()
    configure_logging(cfg.log_level, cfg.log_format)

    @asynccontextmanager
    async def lifespan(app_instance: FastAPI):
        app_instance.state.settings = cfg
        app_instance.state.started_at = time.monotonic()
        app_instance.state.health_lock = threading.Lock()
        app_instance.state.cron_ping_count = 0
        app_instance.state.last_cron_ping = None
        logger.info(
            "Backend server ready (env=%s) — waiting for cronjob requests on http://%s:%d/health",
            cfg.environment,
            cfg.host,
            cfg.port,
        )
        try:
            yield
        finally:
            logger.info("Backend server shut down cleanly")

    app_instance = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        docs_url="/docs" if cfg.docs_enabled else None,
        redoc_url="/redoc" if cfg.docs_enabled else None,
        openapi_url="/openapi.json" if cfg.docs_enabled else None,
        lifespan=lifespan,
    )

    app_instance.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "HEAD", "OPTIONS"],
        allow_headers=["*"],
    )

    @app_instance.middleware("http")
    async def request_context_middleware(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.state.request_id = request_id
        start = time.perf_counter()

        response = await call_next(request)

        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"

        # /health logs a dedicated CRONJOB RECEIVED console line; avoid duplicate INFO noise.
        log_fn = logger.debug if request.url.path == "/health" else logger.info
        log_fn(
            "%s %s -> %d (%.2fms)",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    @app_instance.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None)
        logger.exception(
            "Unhandled error processing request",
            extra={"request_id": request_id, "path": request.url.path},
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Internal server error", "request_id": request_id},
        )

    @app_instance.api_route(
        "/",
        methods=["GET", "HEAD"],
        tags=["meta"],
        response_model=ServiceInfoResponse,
        summary="Service metadata",
    )
    def root() -> ServiceInfoResponse:
        return ServiceInfoResponse(
            service=cfg.app_name,
            version=cfg.app_version,
            environment=cfg.environment,
            endpoints={"health": "/health"},
        )

    app_instance.include_router(api_router)
    return app_instance


app = create_app()
