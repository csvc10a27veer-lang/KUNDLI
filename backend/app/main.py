"""FastAPI application entrypoint for Vedic Jyotish Sansthan Prayagraj."""

import asyncio
from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

from app.config import get_settings
from app.db import close_db, connect_db, get_db
from app.routers import admin, auth, kundlis, locations, payments, settings
from app.services.payment_fulfillment import run_reconciliation_sweep

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("vjsp")


async def _reconcile_loop(stop_event: asyncio.Event, interval_seconds: int) -> None:
    await asyncio.sleep(10)
    while not stop_event.is_set():
        try:
            cfg = get_settings()
            if cfg.cashfree_configured:
                await run_reconciliation_sweep(get_db(), cfg, limit=20)
        except Exception as exc:
            logger.warning("Background payment reconciliation error: %s", type(exc).__name__)
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=max(30, interval_seconds))
        except asyncio.TimeoutError:
            continue


@asynccontextmanager
async def lifespan(_: FastAPI):
    cfg = get_settings()
    if cfg.environment == "production" and "CHANGE_ME" in cfg.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY must be set to a strong secret in production.")
    logger.info("Starting %s in %s mode (ephemeris=%s)", cfg.app_name, cfg.environment, cfg.ephemeris_provider)
    await connect_db(cfg)
    stop_event = asyncio.Event()
    reconcile_task: asyncio.Task | None = None
    if cfg.cashfree_reconcile_enabled:
        reconcile_task = asyncio.create_task(
            _reconcile_loop(stop_event, cfg.cashfree_reconcile_interval_seconds)
        )
    try:
        yield
    finally:
        stop_event.set()
        if reconcile_task is not None:
            reconcile_task.cancel()
            try:
                await reconcile_task
            except asyncio.CancelledError:
                pass
        await close_db()


def create_app() -> FastAPI:
    cfg = get_settings()
    app = FastAPI(
        title=f"{cfg.app_name} API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(locations.router)
    app.include_router(kundlis.router)
    app.include_router(settings.router)
    app.include_router(payments.router)

    @app.exception_handler(ServerSelectionTimeoutError)
    async def db_timeout_handler(_: Request, exc: ServerSelectionTimeoutError):
        logger.error("MongoDB unreachable: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "detail": "Database connection unavailable. Please check your internet connection or MongoDB settings and try again."
            },
        )

    @app.exception_handler(PyMongoError)
    async def db_error_handler(_: Request, exc: PyMongoError):
        logger.error("MongoDB error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"detail": "A database error occurred. Please try again."},
        )

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "service": cfg.app_name, "environment": cfg.environment}

    return app


app = create_app()
