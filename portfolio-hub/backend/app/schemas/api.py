from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.domain import ConvertedMoney, PositionSide


class _Base(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)


class LoginRequest(_Base):
    email: str
    password: str


class MeResponse(_Base):
    id: int
    email: str
    preferred_display_currency: str
    is_admin: bool


class SettingsResponse(_Base):
    preferred_display_currency: str
    supported_display_currencies: list[str]
    mode: str  # "mock" | "live"
    saxo_mode: str
    ig_mode: str
    ibkr_mode: str


class SettingsUpdate(_Base):
    preferred_display_currency: str | None = None


class ConnectionResponse(_Base):
    id: int
    broker: str
    environment: str
    status: str
    broker_user_ref: str | None = None
    last_sync_at: datetime | None = None
    last_success_at: datetime | None = None
    last_error_at: datetime | None = None
    last_error_message: str | None = None
    mode: str  # "mock" | "live"


class KpiStripResponse(_Base):
    display_currency: str
    nav: Decimal
    cash: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    gross_exposure: Decimal
    net_exposure: Decimal
    margin_used: Decimal
    open_positions_count: int
    connected_brokers_count: int
    last_sync_at: datetime | None = None


class AllocationSlice(_Base):
    label: str
    amount: Decimal
    weight: float


class AllocationResponse(_Base):
    display_currency: str
    group_by: str
    slices: list[AllocationSlice]


class TopPosition(_Base):
    symbol: str | None = None
    instrument_name: str | None = None
    broker: str
    account_id: str
    side: PositionSide
    market_value: ConvertedMoney
    weight: float


class PortfolioSummaryResponse(_Base):
    kpis: KpiStripResponse
    broker_allocation: list[AllocationSlice]
    asset_class_allocation: list[AllocationSlice]
    currency_allocation: list[AllocationSlice]
    top_positions: list[TopPosition]
    demo_mode: bool


class AccountRow(_Base):
    broker: str
    account_id: str
    name: str | None = None
    base_currency: str
    account_type: str | None = None
    status: str | None = None
    nav: ConvertedMoney
    cash: ConvertedMoney
    margin_used: ConvertedMoney
    open_positions_count: int
    connection_id: int
    connection_status: str
    last_sync_at: datetime | None = None


class AccountsResponse(_Base):
    display_currency: str
    rows: list[AccountRow]


class PositionRow(_Base):
    id: int
    broker: str
    account_id: str
    symbol: str | None = None
    instrument_name: str | None = None
    instrument_key: str
    asset_class: str | None = None
    side: PositionSide
    quantity: Decimal | None = None
    avg_open_price: Decimal | None = None
    market_price: Decimal | None = None
    market_value: ConvertedMoney
    unrealized_pnl: ConvertedMoney
    realized_pnl: ConvertedMoney | None = None
    instrument_currency: str
    weight: float
    snapshot_at: datetime
    raw: dict[str, Any] | None = None


class PositionsResponse(_Base):
    display_currency: str
    rows: list[PositionRow]
    total_market_value: Decimal


class OrderRow(_Base):
    id: int
    broker: str
    account_id: str
    symbol: str | None = None
    side: str | None = None
    order_type: str | None = None
    quantity: Decimal | None = None
    limit_price: Decimal | None = None
    stop_price: Decimal | None = None
    status: str | None = None
    updated_at: datetime


class OrdersResponse(_Base):
    display_currency: str
    rows: list[OrderRow]


class ExposureResponse(_Base):
    display_currency: str
    gross_exposure: Decimal
    net_exposure: Decimal
    long_exposure: Decimal
    short_exposure: Decimal
    by_currency_gross: list[AllocationSlice]
    by_currency_net: list[AllocationSlice]
    by_broker_gross: list[AllocationSlice]
    by_asset_class_gross: list[AllocationSlice]


class PerformancePoint(_Base):
    t: datetime
    nav: Decimal
    pnl: Decimal


class PerformanceResponse(_Base):
    display_currency: str
    range: str
    series: list[PerformancePoint] = Field(default_factory=list)


class ResyncResponse(_Base):
    triggered: int
    errors: list[str] = Field(default_factory=list)
