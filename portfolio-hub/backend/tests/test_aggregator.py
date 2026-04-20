"""Sanity tests for the aggregator against an in-memory SQLite DB seeded by hand.

We don't exercise the scheduler; we populate `balances`, `positions`, and
`fx_rates` directly and assert the math is deterministic and display-currency
switching doesn't mutate native rows.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.models.balance import Balance
from app.db.models.broker_account import BrokerAccount
from app.db.models.broker_connection import BrokerConnection
from app.db.models.fx_rate import FxRate
from app.db.models.position import Position
from app.db.models.user import User
from app.services.portfolio.aggregator import compute_summary
from app.services.portfolio.fx import DBFxProvider


def _make_db():
    # SQLite in-memory so tests are hermetic.
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)()


def _seed(db):
    u = User(email="t@t", password_hash="x", preferred_display_currency="EUR", is_admin=True)
    db.add(u)
    db.flush()
    c = BrokerConnection(user_id=u.id, broker="saxo", environment="sim", status="connected")
    db.add(c)
    db.flush()
    db.add(BrokerAccount(connection_id=c.id, broker="saxo", broker_account_id="ACC1", base_currency="EUR"))
    now = datetime.now(tz=timezone.utc)
    db.add(
        Balance(
            connection_id=c.id, broker="saxo", broker_account_id="ACC1", currency="EUR",
            cash_balance=Decimal("10000"), net_liquidation_value=Decimal("12000"),
            margin_used=Decimal("500"), snapshot_at=now,
        )
    )
    db.add(
        Position(
            connection_id=c.id, broker="saxo", broker_account_id="ACC1",
            broker_position_id="P1", instrument_key="saxo:Stock:1",
            symbol="AAPL", instrument_name="Apple", asset_class="Stock",
            side="LONG", quantity=Decimal("10"),
            avg_open_price=Decimal("100"), market_price=Decimal("110"),
            market_value=Decimal("1100"), unrealized_pnl=Decimal("100"),
            instrument_currency="USD", pnl_currency="USD", snapshot_at=now,
        )
    )
    db.add(
        Position(
            connection_id=c.id, broker="saxo", broker_account_id="ACC1",
            broker_position_id="P2", instrument_key="saxo:FxSpot:21",
            symbol="EURUSD", instrument_name="EURUSD", asset_class="FxSpot",
            side="SHORT", quantity=Decimal("1000"),
            avg_open_price=Decimal("1.10"), market_price=Decimal("1.08"),
            market_value=Decimal("1080"), unrealized_pnl=Decimal("20"),
            instrument_currency="USD", pnl_currency="USD", snapshot_at=now,
        )
    )
    # EUR -> USD 1.10 means 1 EUR = 1.10 USD, so 1 USD ≈ 0.9091 EUR.
    db.add(FxRate(base_currency="EUR", quote_currency="USD", rate=Decimal("1.10"), as_of=now, source="test"))
    db.add(FxRate(base_currency="USD", quote_currency="EUR", rate=Decimal("0.90909"), as_of=now, source="test"))
    db.add(FxRate(base_currency="EUR", quote_currency="EUR", rate=Decimal("1"), as_of=now, source="test"))
    db.commit()
    return u


def test_summary_is_deterministic_and_positions_counted():
    db = _make_db()
    _seed(db)
    provider = DBFxProvider(db)
    s1 = compute_summary(db, provider, "EUR")
    s2 = compute_summary(db, provider, "EUR")
    assert s1.kpis.open_positions_count == 2
    assert s1.kpis.connected_brokers_count == 1
    assert s1.kpis.nav == s2.kpis.nav
    # Gross > Net because of short
    assert s1.kpis.gross_exposure > abs(s1.kpis.net_exposure)


def test_switching_display_currency_does_not_mutate_native_rows():
    db = _make_db()
    _seed(db)
    provider = DBFxProvider(db)
    # Capture native position values first.
    pos_before = {(p.broker_position_id): p.market_value for p in db.query(Position).all()}
    compute_summary(db, provider, "EUR")
    compute_summary(db, provider, "USD")
    pos_after = {(p.broker_position_id): p.market_value for p in db.query(Position).all()}
    assert pos_before == pos_after


def test_usd_summary_is_larger_number_than_eur():
    db = _make_db()
    _seed(db)
    provider = DBFxProvider(db)
    eur = compute_summary(db, provider, "EUR").kpis.nav
    usd = compute_summary(db, provider, "USD").kpis.nav
    # EUR -> USD rate > 1, so USD representation must be the larger number.
    assert usd > eur
