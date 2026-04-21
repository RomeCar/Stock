from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import setup_logging
from app.api.routes import auth, connections, health, portfolio, settings as settings_routes
from app.db.session import SessionLocal
from app.services.portfolio.seed import seed_all
from app.workers.scheduler import shutdown_scheduler, start_scheduler

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    s = get_settings()
    logger.info("Portfolio Hub starting (env=%s, saxo_mode=%s, ig_mode=%s)",
                s.app_env, "mock" if s.saxo_mock_mode else "live",
                "mock" if s.ig_mock_mode else "live")
    db = SessionLocal()
    try:
        seed_all(db)
    except Exception:
        logger.exception("seed failed at startup")
    finally:
        db.close()
    start_scheduler()
    try:
        yield
    finally:
        shutdown_scheduler()


def create_app() -> FastAPI:
    s = get_settings()
    app = FastAPI(
        title="Portfolio Hub",
        version="0.1.0",
        description="Local-first, read-only multi-broker portfolio aggregator.",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(connections.router)
    app.include_router(portfolio.router)
    app.include_router(settings_routes.router)
    return app


app = create_app()
