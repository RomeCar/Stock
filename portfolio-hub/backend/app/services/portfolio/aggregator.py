"""Portfolio aggregation in a chosen display currency.

All inputs are read from the native-currency rows in `balances` and
`positions`. Conversion to the display currency happens here, on demand,
via the injected FX provider. Nothing is ever mutated on the DB rows.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.balance import Balance
from app.db.models.broker_account import BrokerAccount
from app.db.models.broker_connection import BrokerConnection
from app.db.models.position import Position
from app.schemas.api import (
    AccountRow,
    AllocationSlice,
    ExposureResponse,
    KpiStripResponse,
    PortfolioSummaryResponse,
    PositionRow,
    TopPosition,
)
from app.schemas.domain import ConvertedMoney, PositionSide
from app.services.portfolio.fx import (
    FXRateProvider,
    convert_balance_valuation,
    convert_money,
    convert_position_valuation,
)


def _latest_balances(db: Session) -> list[Balance]:
    """Return the newest balance row per (broker, broker_account_id, currency)."""
    rows = db.execute(select(Balance).order_by(Balance.snapshot_at.desc())).scalars().all()
    seen: dict[tuple[str, str, str], Balance] = {}
    for r in rows:
        key = (r.broker, r.broker_account_id, r.currency)
        if key not in seen:
            seen[key] = r
    return list(seen.values())


def _latest_positions(db: Session) -> list[Position]:
    rows = db.execute(select(Position).order_by(Position.snapshot_at.desc())).scalars().all()
    seen: dict[tuple[str, str, str], Position] = {}
    for r in rows:
        key = (r.broker, r.broker_account_id, r.broker_position_id)
        if key not in seen:
            seen[key] = r
    return list(seen.values())


@dataclass
class _Bucket:
    amount: Decimal = Decimal("0")

    def add(self, v: Decimal | None) -> None:
        if v is not None:
            self.amount += v


def _slices_from_buckets(buckets: dict[str, _Bucket]) -> list[AllocationSlice]:
    total = sum((b.amount for b in buckets.values()), start=Decimal("0"))
    out: list[AllocationSlice] = []
    for label, bucket in buckets.items():
        weight = float(bucket.amount / total) if total != 0 else 0.0
        out.append(AllocationSlice(label=label, amount=bucket.amount, weight=weight))
    out.sort(key=lambda s: s.amount, reverse=True)
    return out


def compute_summary(
    db: Session,
    provider: FXRateProvider,
    display_currency: str,
    as_of: datetime | None = None,
    demo_mode: bool = False,
) -> PortfolioSummaryResponse:
    display_currency = display_currency.upper()
    balances = _latest_balances(db)
    positions = _latest_positions(db)

    nav = Decimal("0")
    cash = Decimal("0")
    margin_used = Decimal("0")

    for b in balances:
        conv = convert_balance_valuation(
            provider,
            cash=b.cash_balance,
            nav=b.net_liquidation_value,
            margin_used=b.margin_used,
            currency=b.currency,
            display_currency=display_currency,
            as_of=as_of,
        )
        nav += conv["nav"].display_amount or Decimal("0")
        cash += conv["cash"].display_amount or Decimal("0")
        margin_used += conv["margin_used"].display_amount or Decimal("0")

    unrealized = Decimal("0")
    realized = Decimal("0")
    gross_exposure = Decimal("0")
    net_exposure = Decimal("0")

    broker_alloc: dict[str, _Bucket] = {}
    asset_alloc: dict[str, _Bucket] = {}
    currency_alloc: dict[str, _Bucket] = {}
    display_mvs: list[tuple[Position, ConvertedMoney]] = []

    for p in positions:
        conv = convert_position_valuation(
            provider,
            market_value=p.market_value,
            unrealized_pnl=p.unrealized_pnl,
            realized_pnl=p.realized_pnl,
            instrument_currency=p.instrument_currency,
            pnl_currency=p.pnl_currency,
            display_currency=display_currency,
            as_of=as_of,
        )
        mv = conv["market_value"].display_amount or Decimal("0")
        upnl = conv["unrealized_pnl"].display_amount or Decimal("0")
        rpnl = conv["realized_pnl"].display_amount or Decimal("0")

        sign = Decimal("1") if p.side == PositionSide.LONG.value else Decimal("-1")
        signed_mv = mv * sign
        gross_exposure += abs(mv)
        net_exposure += signed_mv
        unrealized += upnl
        realized += rpnl

        broker_alloc.setdefault(p.broker, _Bucket()).add(abs(mv))
        asset_alloc.setdefault(p.asset_class or "Unknown", _Bucket()).add(abs(mv))
        currency_alloc.setdefault(p.instrument_currency, _Bucket()).add(abs(mv))
        display_mvs.append((p, conv["market_value"]))

    last_sync = _latest_sync(db)

    kpis = KpiStripResponse(
        display_currency=display_currency,
        nav=nav,
        cash=cash,
        unrealized_pnl=unrealized,
        realized_pnl=realized,
        gross_exposure=gross_exposure,
        net_exposure=net_exposure,
        margin_used=margin_used,
        open_positions_count=len(positions),
        connected_brokers_count=_count_connected_brokers(db),
        last_sync_at=last_sync,
    )

    top_n = sorted(display_mvs, key=lambda pair: (pair[1].display_amount or Decimal("0")), reverse=True)[:5]
    total_gross = gross_exposure if gross_exposure != 0 else Decimal("1")
    top_positions = [
        TopPosition(
            symbol=p.symbol,
            instrument_name=p.instrument_name,
            broker=p.broker,
            account_id=p.broker_account_id,
            side=PositionSide(p.side),
            market_value=mv,
            weight=float((mv.display_amount or Decimal("0")) / total_gross),
        )
        for p, mv in top_n
    ]

    return PortfolioSummaryResponse(
        kpis=kpis,
        broker_allocation=_slices_from_buckets(broker_alloc),
        asset_class_allocation=_slices_from_buckets(asset_alloc),
        currency_allocation=_slices_from_buckets(currency_alloc),
        top_positions=top_positions,
        demo_mode=demo_mode,
    )


def compute_exposure(
    db: Session, provider: FXRateProvider, display_currency: str, as_of: datetime | None = None
) -> ExposureResponse:
    display_currency = display_currency.upper()
    positions = _latest_positions(db)
    gross = Decimal("0")
    net = Decimal("0")
    long_ = Decimal("0")
    short = Decimal("0")
    by_ccy_gross: dict[str, _Bucket] = {}
    by_ccy_net: dict[str, _Bucket] = {}
    by_broker_gross: dict[str, _Bucket] = {}
    by_asset_gross: dict[str, _Bucket] = {}
    for p in positions:
        mv = convert_money(provider, p.market_value, p.instrument_currency, display_currency, as_of).display_amount or Decimal("0")
        sign = Decimal("1") if p.side == PositionSide.LONG.value else Decimal("-1")
        gross += abs(mv)
        net += sign * mv
        if sign > 0:
            long_ += abs(mv)
        else:
            short += abs(mv)
        by_ccy_gross.setdefault(p.instrument_currency, _Bucket()).add(abs(mv))
        by_ccy_net.setdefault(p.instrument_currency, _Bucket()).add(sign * mv)
        by_broker_gross.setdefault(p.broker, _Bucket()).add(abs(mv))
        by_asset_gross.setdefault(p.asset_class or "Unknown", _Bucket()).add(abs(mv))
    return ExposureResponse(
        display_currency=display_currency,
        gross_exposure=gross,
        net_exposure=net,
        long_exposure=long_,
        short_exposure=short,
        by_currency_gross=_slices_from_buckets(by_ccy_gross),
        by_currency_net=_slices_from_buckets(by_ccy_net),
        by_broker_gross=_slices_from_buckets(by_broker_gross),
        by_asset_class_gross=_slices_from_buckets(by_asset_gross),
    )


def compute_accounts(
    db: Session, provider: FXRateProvider, display_currency: str, as_of: datetime | None = None
) -> list[AccountRow]:
    display_currency = display_currency.upper()
    accounts = db.execute(select(BrokerAccount)).scalars().all()
    conns = {c.id: c for c in db.execute(select(BrokerConnection)).scalars().all()}
    balances = {(b.broker, b.broker_account_id): b for b in _latest_balances(db)}
    positions = _latest_positions(db)
    pos_counts: dict[tuple[str, str], int] = {}
    for p in positions:
        pos_counts[(p.broker, p.broker_account_id)] = pos_counts.get((p.broker, p.broker_account_id), 0) + 1
    rows: list[AccountRow] = []
    for acc in accounts:
        key = (acc.broker, acc.broker_account_id)
        bal = balances.get(key)
        conv = (
            convert_balance_valuation(
                provider,
                cash=bal.cash_balance if bal else None,
                nav=bal.net_liquidation_value if bal else None,
                margin_used=bal.margin_used if bal else None,
                currency=bal.currency if bal else acc.base_currency,
                display_currency=display_currency,
                as_of=as_of,
            )
            if bal
            else {
                "cash": convert_money(provider, None, acc.base_currency, display_currency, as_of),
                "nav": convert_money(provider, None, acc.base_currency, display_currency, as_of),
                "margin_used": convert_money(provider, None, acc.base_currency, display_currency, as_of),
            }
        )
        conn = conns.get(acc.connection_id)
        rows.append(
            AccountRow(
                broker=acc.broker,
                account_id=acc.broker_account_id,
                name=acc.broker_account_name,
                base_currency=acc.base_currency,
                account_type=acc.account_type,
                status=acc.status,
                nav=conv["nav"],
                cash=conv["cash"],
                margin_used=conv["margin_used"],
                open_positions_count=pos_counts.get(key, 0),
                connection_id=acc.connection_id,
                connection_status=conn.status if conn else "unknown",
                last_sync_at=conn.last_sync_at if conn else None,
            )
        )
    return rows


def compute_positions(
    db: Session, provider: FXRateProvider, display_currency: str, as_of: datetime | None = None
) -> list[PositionRow]:
    display_currency = display_currency.upper()
    positions = _latest_positions(db)
    total_gross = Decimal("0")
    enriched: list[tuple[Position, dict[str, ConvertedMoney]]] = []
    for p in positions:
        conv = convert_position_valuation(
            provider,
            market_value=p.market_value,
            unrealized_pnl=p.unrealized_pnl,
            realized_pnl=p.realized_pnl,
            instrument_currency=p.instrument_currency,
            pnl_currency=p.pnl_currency,
            display_currency=display_currency,
            as_of=as_of,
        )
        total_gross += abs(conv["market_value"].display_amount or Decimal("0"))
        enriched.append((p, conv))
    rows: list[PositionRow] = []
    for p, conv in enriched:
        mv_display = conv["market_value"].display_amount or Decimal("0")
        rows.append(
            PositionRow(
                id=p.id,
                broker=p.broker,
                account_id=p.broker_account_id,
                symbol=p.symbol,
                instrument_name=p.instrument_name,
                instrument_key=p.instrument_key,
                asset_class=p.asset_class,
                side=PositionSide(p.side),
                quantity=p.quantity,
                avg_open_price=p.avg_open_price,
                market_price=p.market_price,
                market_value=conv["market_value"],
                unrealized_pnl=conv["unrealized_pnl"],
                realized_pnl=conv["realized_pnl"],
                instrument_currency=p.instrument_currency,
                weight=float(abs(mv_display) / total_gross) if total_gross != 0 else 0.0,
                snapshot_at=p.snapshot_at,
                raw=p.raw_payload_json,
            )
        )
    rows.sort(key=lambda r: (r.market_value.display_amount or Decimal("0")), reverse=True)
    return rows


def _count_connected_brokers(db: Session) -> int:
    conns = db.execute(select(BrokerConnection)).scalars().all()
    return sum(1 for c in conns if c.status == "connected")


def _latest_sync(db: Session) -> datetime | None:
    conns = db.execute(select(BrokerConnection)).scalars().all()
    latest: datetime | None = None
    for c in conns:
        if c.last_sync_at and (latest is None or c.last_sync_at > latest):
            latest = c.last_sync_at
    return latest
