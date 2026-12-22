"""FastAPI application entrypoint for Vedic Jyotish Sansthan Prayagraj."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError

from app.config import get_settings
from app.db import close_db, connect_db
from app.routers import admin, auth, kundlis, locations, settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("vjsp")


@asynccontextmanager
async def lifespan(_: FastAPI):
    cfg = get_settings()
    if cfg.environment == "production" and "CHANGE_ME" in cfg.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY must be set to a strong secret in production.")
    logger.info("Starting %s in %s mode (ephemeris=%s)", cfg.app_name, cfg.environment, cfg.ephemeris_provider)
    await connect_db(cfg)
    yield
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
