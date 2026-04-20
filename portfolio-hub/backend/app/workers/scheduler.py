from __future__ import annotations

import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.db.models.user import User
from app.services.portfolio.snapshots import create_snapshot
from app.services.portfolio.sync import sync_all_connections

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def _with_db(fn):
    def wrapper():
        db = SessionLocal()
        try:
            fn(db)
        except Exception:
            logger.exception("scheduler job failed: %s", fn.__name__)
        finally:
            db.close()
    return wrapper


@_with_db
def sync_connections_job(db) -> None:
    count, errors = sync_all_connections(db)
    logger.info("sync_connections_job done count=%s errors=%s", count, len(errors))


@_with_db
def create_hourly_snapshot_job(db) -> None:
    settings = get_settings()
    user = db.query(User).first()
    if not user:
        return
    for ccy in settings.supported_display_currencies:
        create_snapshot(db, user.id, ccy, demo_mode=settings.any_mock_mode)


@_with_db
def create_daily_snapshot_job(db) -> None:
    settings = get_settings()
    user = db.query(User).first()
    if not user:
        return
    for ccy in settings.supported_display_currencies:
        create_snapshot(db, user.id, ccy, demo_mode=settings.any_mock_mode)


@_with_db
def refresh_price_cache_job(db) -> None:
    # In mock mode prices move in mapper at sync time; no-op placeholder.
    return


@_with_db
def refresh_fx_rates_job(db) -> None:
    # Pluggable FX: no-op in mock mode; a real provider would insert fresh rows.
    return


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    s = BackgroundScheduler(timezone="UTC")
    s.add_job(sync_connections_job, IntervalTrigger(minutes=10), id="sync-connections", replace_existing=True)
    s.add_job(refresh_price_cache_job, IntervalTrigger(minutes=1), id="refresh-prices", replace_existing=True)
    s.add_job(refresh_fx_rates_job, IntervalTrigger(hours=1), id="refresh-fx", replace_existing=True)
    s.add_job(create_hourly_snapshot_job, CronTrigger(minute=5), id="snapshot-hourly", replace_existing=True)
    s.add_job(create_daily_snapshot_job, CronTrigger(hour=0, minute=10), id="snapshot-daily", replace_existing=True)
    s.start()
    _scheduler = s
    logger.info("scheduler started")


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
