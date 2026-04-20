from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

MONEY = Numeric(24, 6)


class PortfolioSnapshot(Base):
    __tablename__ = "portfolio_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    display_currency: Mapped[str] = mapped_column(String(8), nullable=False)

    nav_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    cash_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    gross_exposure_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    net_exposure_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    unrealized_pnl_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)
    realized_pnl_display_ccy: Mapped[Decimal | None] = mapped_column(MONEY, nullable=True)

    snapshot_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_portfolio_snapshots_user_at", "user_id", "snapshot_at"),
    )
