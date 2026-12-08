"""FastAPI application entrypoint for Vedic Jyotish Sansthan Prayagraj."""

from contextlib import asynccontextmanager
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import close_db, connect_db
from app.routers import auth, kundlis, locations, settings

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
    app.include_router(locations.router)
    app.include_router(kundlis.router)
    app.include_router(settings.router)

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "service": cfg.app_name, "environment": cfg.environment}

    return app


app = create_app()
