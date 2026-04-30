"""Idempotent seed for first boot: admin user, mock connections, historical snapshots, FX."""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.models.broker_connection import BrokerConnection
from app.db.models.fx_rate import FxRate
from app.db.models.portfolio_snapshot import PortfolioSnapshot
from app.db.models.user import User
from app.services.portfolio.sync import sync_connection
from app.services.portfolio.snapshots import create_snapshot

logger = logging.getLogger(__name__)


# Base EUR quotes used to seed fx_rates. Cross-pairs are resolved via the
# pivot at query time so we only need EUR->X and X->EUR rows.
_EUR_QUOTES: dict[str, Decimal] = {
    "EUR": Decimal("1.0000"),
    "USD": Decimal("1.0810"),
    "AUD": Decimal("1.6420"),
    "DKK": Decimal("7.4590"),
}


def _seed_admin(db: Session) -> User:
    settings = get_settings()
    user = db.execute(select(User).where(User.email == settings.app_admin_email)).scalar_one_or_none()
    if user is None:
        user = User(
            email=settings.app_admin_email,
            password_hash=hash_password(settings.app_admin_password),
            preferred_display_currency=settings.app_default_display_currency,
            is_admin=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("seeded admin user %s", user.email)
    return user


def _seed_fx(db: Session) -> None:
    existing = db.execute(select(FxRate).limit(1)).scalar_one_or_none()
    if existing is not None:
        return
    now = datetime.now(tz=timezone.utc)
    for days in range(0, 91):
        as_of = now - timedelta(days=days)
        drift = Decimal("1") + Decimal(str(((days % 10) - 5) / 1000))  # +/- 0.5% drift
        for quote, rate in _EUR_QUOTES.items():
            db.add(
                FxRate(
                    base_currency="EUR",
                    quote_currency=quote,
                    rate=(rate * drift).quantize(Decimal("0.0001")),
                    as_of=as_of,
                    source="mock-seed",
                )
            )
            if quote != "EUR":
                inv = (Decimal("1") / (rate * drift)).quantize(Decimal("0.0001"))
                db.add(
                    FxRate(
                        base_currency=quote,
                        quote_currency="EUR",
                        rate=inv,
                        as_of=as_of,
                        source="mock-seed",
                    )
                )
    db.commit()
    logger.info("seeded 91 days of mock FX rates")


def _ensure_connection(db: Session, user: User, broker: str, environment: str) -> BrokerConnection:
    row = db.execute(
        select(BrokerConnection).where(
            and_(BrokerConnection.user_id == user.id, BrokerConnection.broker == broker)
        )
    ).scalar_one_or_none()
    if row is None:
        row = BrokerConnection(
            user_id=user.id,
            broker=broker,
            environment=environment,
            status="disconnected",
        )
        db.add(row)
        db.commit()
        db.refresh(row)
    return row


def _seed_historical_snapshots(db: Session, user: User) -> None:
    settings = get_settings()
    existing = db.execute(select(PortfolioSnapshot).limit(1)).scalar_one_or_none()
    if existing is not None:
        return
    for days in range(90, 0, -1):
        snap = create_snapshot(db, user.id, settings.app_default_display_currency, demo_mode=True)
        # rewrite timestamp backdated
        snap.snapshot_at = datetime.now(tz=timezone.utc) - timedelta(days=days)
        db.commit()


def seed_all(db: Session) -> None:
    settings = get_settings()
    user = _seed_admin(db)
    _seed_fx(db)
    saxo_conn = _ensure_connection(db, user, "saxo", settings.saxo_env.lower())
    ig_conn = _ensure_connection(db, user, "ig", settings.ig_env.lower())
    ibkr_conn = _ensure_connection(db, user, "ibkr", settings.ibkr_env.lower())
    sync_connection(db, saxo_conn)
    sync_connection(db, ig_conn)
    sync_connection(db, ibkr_conn)
    _seed_historical_snapshots(db, user)
    logger.info("seed complete")
