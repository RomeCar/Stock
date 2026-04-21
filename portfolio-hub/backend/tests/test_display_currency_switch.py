from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.models.balance import Balance
from app.db.models.broker_account import BrokerAccount
from app.db.models.broker_connection import BrokerConnection
from app.db.models.fx_rate import FxRate
from app.db.models.user import User
from app.services.portfolio.aggregator import compute_accounts
from app.services.portfolio.fx import DBFxProvider


def _seed():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    db = sessionmaker(bind=engine, expire_on_commit=False)()
    u = User(email="t@t", password_hash="x", preferred_display_currency="EUR", is_admin=True)
    db.add(u)
    db.flush()
    c = BrokerConnection(user_id=u.id, broker="ig", environment="demo", status="connected")
    db.add(c)
    db.flush()
    db.add(BrokerAccount(connection_id=c.id, broker="ig", broker_account_id="A1", base_currency="AUD"))
    now = datetime.now(tz=timezone.utc)
    db.add(
        Balance(
            connection_id=c.id, broker="ig", broker_account_id="A1", currency="AUD",
            cash_balance=Decimal("10000"), net_liquidation_value=Decimal("10000"), snapshot_at=now,
        )
    )
    # 1 EUR = 1.64 AUD => 1 AUD ≈ 0.6098 EUR.
    db.add(FxRate(base_currency="EUR", quote_currency="AUD", rate=Decimal("1.64"), as_of=now, source="test"))
    db.add(FxRate(base_currency="AUD", quote_currency="EUR", rate=Decimal("0.6098"), as_of=now, source="test"))
    db.add(FxRate(base_currency="EUR", quote_currency="USD", rate=Decimal("1.08"), as_of=now, source="test"))
    db.add(FxRate(base_currency="USD", quote_currency="EUR", rate=Decimal("0.9259"), as_of=now, source="test"))
    db.commit()
    return db


def test_native_currency_is_unchanged_when_switching_display():
    db = _seed()
    provider = DBFxProvider(db)
    eur_rows = compute_accounts(db, provider, "EUR")
    usd_rows = compute_accounts(db, provider, "USD")
    aud_rows = compute_accounts(db, provider, "AUD")
    # Native currency must always be AUD regardless of display.
    for rows in (eur_rows, usd_rows, aud_rows):
        assert rows[0].base_currency == "AUD"
        assert rows[0].nav.native_currency == "AUD"
    # Native cash amount is identical across displays.
    assert eur_rows[0].cash.native_amount == usd_rows[0].cash.native_amount == aud_rows[0].cash.native_amount
    # Display amounts differ.
    assert eur_rows[0].cash.display_amount != usd_rows[0].cash.display_amount
