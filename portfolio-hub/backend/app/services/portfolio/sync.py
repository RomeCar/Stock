from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import and_, delete, select
from sqlalchemy.orm import Session

from app.db.models.balance import Balance
from app.db.models.broker_account import BrokerAccount
from app.db.models.broker_connection import BrokerConnection
from app.db.models.order import Order
from app.db.models.position import Position
from app.schemas.domain import (
    NormalizedAccount,
    NormalizedBalance,
    NormalizedOrder,
    NormalizedPosition,
)
from app.services.brokers.base import BaseBrokerClient
from app.services.brokers.ibkr import IBKRBrokerClient
from app.services.brokers.ig import IGBrokerClient
from app.services.brokers.saxo import SaxoBrokerClient

logger = logging.getLogger(__name__)


# Single registry. Adding a broker = one entry here + a folder under
# services/brokers/<name>/. No other code in this file changes.
_BROKER_REGISTRY: dict[str, type[BaseBrokerClient]] = {
    "saxo": SaxoBrokerClient,
    "ig": IGBrokerClient,
    "ibkr": IBKRBrokerClient,
}


def client_for(connection: BrokerConnection) -> BaseBrokerClient:
    cls = _BROKER_REGISTRY.get(connection.broker)
    if cls is None:
        raise ValueError(f"Unknown broker: {connection.broker}")
    return cls()


def _upsert_accounts(db: Session, connection: BrokerConnection, items: list[NormalizedAccount]) -> None:
    for item in items:
        row = db.execute(
            select(BrokerAccount).where(
                and_(BrokerAccount.broker == item.broker, BrokerAccount.broker_account_id == item.broker_account_id)
            )
        ).scalar_one_or_none()
        if row is None:
            row = BrokerAccount(
                connection_id=connection.id,
                broker=item.broker,
                broker_account_id=item.broker_account_id,
            )
            db.add(row)
        row.connection_id = connection.id
        row.broker_account_name = item.name
        row.base_currency = item.base_currency
        row.account_type = item.account_type
        row.status = item.status
        row.raw_payload_json = item.raw


def _replace_balances(db: Session, connection: BrokerConnection, items: list[NormalizedBalance]) -> None:
    db.execute(delete(Balance).where(Balance.connection_id == connection.id))
    for item in items:
        db.add(
            Balance(
                connection_id=connection.id,
                broker=item.broker,
                broker_account_id=item.broker_account_id,
                currency=item.currency,
                cash_balance=item.cash_balance,
                available_funds=item.available_funds,
                margin_used=item.margin_used,
                margin_available=item.margin_available,
                net_liquidation_value=item.net_liquidation_value,
                snapshot_at=item.snapshot_at,
                raw_payload_json=item.raw,
            )
        )


def _replace_positions(db: Session, connection: BrokerConnection, items: list[NormalizedPosition]) -> None:
    db.execute(delete(Position).where(Position.connection_id == connection.id))
    for item in items:
        db.add(
            Position(
                connection_id=connection.id,
                broker=item.broker,
                broker_account_id=item.broker_account_id,
                broker_position_id=item.broker_position_id,
                instrument_key=item.instrument_key,
                instrument_id=item.instrument_id,
                symbol=item.symbol,
                instrument_name=item.instrument_name,
                asset_class=item.asset_class,
                side=item.side.value,
                quantity=item.quantity,
                avg_open_price=item.avg_open_price,
                market_price=item.market_price,
                market_value=item.market_value,
                cost_value=item.cost_value,
                unrealized_pnl=item.unrealized_pnl,
                realized_pnl=item.realized_pnl,
                instrument_currency=item.instrument_currency,
                pnl_currency=item.pnl_currency,
                snapshot_at=item.snapshot_at,
                raw_payload_json=item.raw,
            )
        )


def _replace_orders(db: Session, connection: BrokerConnection, items: list[NormalizedOrder]) -> None:
    db.execute(delete(Order).where(Order.connection_id == connection.id))
    for item in items:
        db.add(
            Order(
                connection_id=connection.id,
                broker=item.broker,
                broker_account_id=item.broker_account_id,
                broker_order_id=item.broker_order_id,
                symbol=item.symbol,
                side=item.side,
                order_type=item.order_type,
                quantity=item.quantity,
                limit_price=item.limit_price,
                stop_price=item.stop_price,
                status=item.status,
                raw_payload_json=item.raw,
            )
        )


def sync_connection(db: Session, connection: BrokerConnection) -> None:
    now = datetime.now(tz=timezone.utc)
    connection.last_sync_at = now
    try:
        client = client_for(connection)
        client.refresh_auth_if_needed()
        accounts = client.fetch_accounts()
        balances = client.fetch_balances()
        positions = client.fetch_positions()
        orders = client.fetch_orders()
        _upsert_accounts(db, connection, accounts)
        _replace_balances(db, connection, balances)
        _replace_positions(db, connection, positions)
        _replace_orders(db, connection, orders)
        connection.status = "connected"
        connection.last_success_at = now
        connection.last_error_at = None
        connection.last_error_message = None
        db.commit()
        logger.info("sync ok broker=%s connection_id=%s", connection.broker, connection.id)
    except Exception as e:  # isolate per-broker failures
        db.rollback()
        connection.last_error_at = now
        connection.last_error_message = str(e)[:500]
        connection.status = "error"
        db.commit()
        logger.exception("sync failed broker=%s connection_id=%s", connection.broker, connection.id)


def sync_all_connections(db: Session) -> tuple[int, list[str]]:
    conns = db.execute(select(BrokerConnection)).scalars().all()
    errors: list[str] = []
    for c in conns:
        try:
            sync_connection(db, c)
        except Exception as e:  # pragma: no cover - guard rail
            errors.append(f"{c.broker}:{c.id}:{e}")
    return len(conns), errors
