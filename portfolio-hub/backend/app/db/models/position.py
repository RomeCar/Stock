from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

MONEY = Numeric(24, 8)
QTY = Numeric(24, 8)


class Position(Base):
    __tablename__ = "positions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    connection_id: Mapped[int] = mapped_column(
        ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    broker: Mapped[str] = mapped_column(String(32), nullable=False)
    broker_account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    broker_position_id: Mapped[str] = mapped_column(String(128), nullable=False)

    instrument_key: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    instrument_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    symbol: Mapped[str | None] = mapped_column(String(64), nullable=True)
    instrument_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    asset_class: Mapped[str | None] = mapped_column(String(32), nullable=True)
    side: Mapped[str] = mapped_column(String(8), nullable=False)  # LONG | SHORT

    quantity: Mapped[Decimal | None] = mapped_column(QTY, nullable=True)
    avg_open_price: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    market_price: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    market_value: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    cost_value: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    unrealized_pnl: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    realized_pnl: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)

    instrument_currency: Mapped[str] = mapped_column(String(8), nullable=False)
    pnl_currency: Mapped[str | None] = mapped_column(String(8), nullable=True)

    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    raw_payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_positions_broker_account", "broker", "broker_account_id"),
        Index("ix_positions_snapshot_at", "snapshot_at"),
        Index("ix_positions_unique", "broker", "broker_account_id", "broker_position_id", unique=True),
    )
