from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

MONEY = Numeric(20, 6)


class Balance(Base):
    __tablename__ = "balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    connection_id: Mapped[int] = mapped_column(
        ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True
    )
    broker: Mapped[str] = mapped_column(String(32), nullable=False)
    broker_account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)

    cash_balance: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    available_funds: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    margin_used: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    margin_available: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    net_liquidation_value: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)

    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    raw_payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_balances_broker_account", "broker", "broker_account_id"),
        Index("ix_balances_snapshot_at", "snapshot_at"),
    )
