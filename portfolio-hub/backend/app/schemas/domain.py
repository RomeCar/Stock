from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PositionSide(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class _Base(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class ConvertedMoney(_Base):
    native_amount: Decimal | None
    native_currency: str
    display_amount: Decimal | None
    display_currency: str
    fx_rate: Decimal | None
    fx_as_of: datetime | None


class NormalizedAccount(_Base):
    broker: str
    broker_account_id: str
    name: str | None = None
    base_currency: str
    account_type: str | None = None
    status: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class NormalizedBalance(_Base):
    broker: str
    broker_account_id: str
    currency: str
    cash_balance: Decimal | None = None
    available_funds: Decimal | None = None
    margin_used: Decimal | None = None
    margin_available: Decimal | None = None
    net_liquidation_value: Decimal | None = None
    snapshot_at: datetime
    raw: dict[str, Any] = Field(default_factory=dict)


class NormalizedPosition(_Base):
    broker: str
    broker_account_id: str
    broker_position_id: str
    instrument_key: str
    instrument_id: str | None = None
    symbol: str | None = None
    instrument_name: str | None = None
    asset_class: str | None = None
    side: PositionSide
    quantity: Decimal | None = None
    avg_open_price: Decimal | None = None
    market_price: Decimal | None = None
    market_value: Decimal | None = None
    cost_value: Decimal | None = None
    unrealized_pnl: Decimal | None = None
    realized_pnl: Decimal | None = None
    instrument_currency: str
    pnl_currency: str | None = None
    snapshot_at: datetime
    raw: dict[str, Any] = Field(default_factory=dict)


class NormalizedOrder(_Base):
    broker: str
    broker_account_id: str
    broker_order_id: str
    symbol: str | None = None
    side: str | None = None
    order_type: str | None = None
    quantity: Decimal | None = None
    limit_price: Decimal | None = None
    stop_price: Decimal | None = None
    status: str | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
