from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, db_session, resolved_display_currency
from app.core.config import get_settings
from app.db.models.order import Order
from app.db.models.user import User
from app.schemas.api import (
    AccountsResponse,
    AllocationResponse,
    ExposureResponse,
    OrderRow,
    OrdersResponse,
    PerformanceResponse,
    PortfolioSummaryResponse,
    PositionRow,
    PositionsResponse,
    ResyncResponse,
)
from app.services.portfolio.aggregator import (
    compute_accounts,
    compute_exposure,
    compute_positions,
    compute_summary,
)
from app.services.portfolio.fx import DBFxProvider
from app.services.portfolio.metrics import compute_performance
from app.services.portfolio.sync import sync_all_connections

router = APIRouter(prefix="/api/v1/portfolio", tags=["portfolio"])


@router.get("/summary", response_model=PortfolioSummaryResponse)
def get_summary(
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> PortfolioSummaryResponse:
    return compute_summary(db, DBFxProvider(db), display_currency, demo_mode=get_settings().any_mock_mode)


@router.get("/accounts", response_model=AccountsResponse)
def get_accounts(
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> AccountsResponse:
    rows = compute_accounts(db, DBFxProvider(db), display_currency)
    return AccountsResponse(display_currency=display_currency, rows=rows)


@router.get("/positions", response_model=PositionsResponse)
def get_positions(
    display_currency: str = Depends(resolved_display_currency),
    broker: str | None = Query(default=None),
    account_id: str | None = Query(default=None),
    currency: str | None = Query(default=None),
    asset_class: str | None = Query(default=None),
    side: str | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> PositionsResponse:
    rows: list[PositionRow] = compute_positions(db, DBFxProvider(db), display_currency)
    if broker:
        rows = [r for r in rows if r.broker == broker]
    if account_id:
        rows = [r for r in rows if r.account_id == account_id]
    if currency:
        rows = [r for r in rows if r.instrument_currency.upper() == currency.upper()]
    if asset_class:
        rows = [r for r in rows if (r.asset_class or "").lower() == asset_class.lower()]
    if side:
        rows = [r for r in rows if r.side.value == side.upper()]
    if search:
        q = search.lower()
        rows = [
            r
            for r in rows
            if (r.symbol or "").lower().find(q) >= 0 or (r.instrument_name or "").lower().find(q) >= 0
        ]
    total = sum(((r.market_value.display_amount or 0) for r in rows), start=0)
    return PositionsResponse(display_currency=display_currency, rows=rows, total_market_value=total)


@router.get("/orders", response_model=OrdersResponse)
def get_orders(
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> OrdersResponse:
    orders = db.execute(select(Order)).scalars().all()
    rows = [
        OrderRow(
            id=o.id,
            broker=o.broker,
            account_id=o.broker_account_id,
            symbol=o.symbol,
            side=o.side,
            order_type=o.order_type,
            quantity=o.quantity,
            limit_price=o.limit_price,
            stop_price=o.stop_price,
            status=o.status,
            updated_at=o.updated_at,
        )
        for o in orders
    ]
    return OrdersResponse(display_currency=display_currency, rows=rows)


@router.get("/exposure", response_model=ExposureResponse)
def get_exposure(
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> ExposureResponse:
    return compute_exposure(db, DBFxProvider(db), display_currency)


@router.get("/allocations", response_model=AllocationResponse)
def get_allocations(
    group_by: str = Query(default="broker"),
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> AllocationResponse:
    summary = compute_summary(db, DBFxProvider(db), display_currency, demo_mode=get_settings().any_mock_mode)
    group_by = group_by.lower()
    if group_by == "broker":
        slices = summary.broker_allocation
    elif group_by in ("asset_class", "assetclass", "asset-class"):
        slices = summary.asset_class_allocation
    elif group_by == "currency":
        slices = summary.currency_allocation
    else:
        raise HTTPException(status_code=400, detail="group_by must be one of: broker, asset_class, currency")
    return AllocationResponse(display_currency=display_currency, group_by=group_by, slices=slices)


@router.get("/performance", response_model=PerformanceResponse)
def get_performance(
    range: str = Query(default="1M"),
    display_currency: str = Depends(resolved_display_currency),
    db: Session = Depends(db_session),
    user: User = Depends(current_user),
) -> PerformanceResponse:
    return compute_performance(db, user.id, display_currency, range)


@router.post("/resync", response_model=ResyncResponse)
def resync(
    db: Session = Depends(db_session),
    _: User = Depends(current_user),
) -> ResyncResponse:
    count, errors = sync_all_connections(db)
    return ResyncResponse(triggered=count, errors=errors)
