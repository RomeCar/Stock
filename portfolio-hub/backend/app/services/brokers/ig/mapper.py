from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from app.schemas.domain import (
    NormalizedAccount,
    NormalizedBalance,
    NormalizedOrder,
    NormalizedPosition,
    PositionSide,
)

BROKER = "ig"


def _to_decimal(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


def ig_instrument_key(epic: str | None) -> str:
    return f"ig:{epic or 'UNKNOWN'}"


def map_accounts(payload: dict) -> list[NormalizedAccount]:
    out: list[NormalizedAccount] = []
    for a in (payload or {}).get("accounts", []):
        out.append(
            NormalizedAccount(
                broker=BROKER,
                broker_account_id=a["accountId"],
                name=a.get("accountName"),
                base_currency=a.get("currency", "GBP"),
                account_type=a.get("accountType"),
                status=a.get("status"),
                raw=a,
            )
        )
    return out


def map_balances(payload: dict) -> list[NormalizedBalance]:
    out: list[NormalizedBalance] = []
    now = datetime.now(tz=timezone.utc)
    for a in (payload or {}).get("accounts", []):
        bal = a.get("balance") or {}
        out.append(
            NormalizedBalance(
                broker=BROKER,
                broker_account_id=a["accountId"],
                currency=a.get("currency", "GBP"),
                cash_balance=_to_decimal(bal.get("balance")),
                available_funds=_to_decimal(bal.get("available")),
                margin_used=_to_decimal(bal.get("deposit")),
                margin_available=_to_decimal(bal.get("available")),
                net_liquidation_value=(
                    (_to_decimal(bal.get("balance")) or Decimal("0"))
                    + (_to_decimal(bal.get("profitLoss")) or Decimal("0"))
                ),
                snapshot_at=now,
                raw=a,
            )
        )
    return out


def _asset_class_from_ig(instrument_type: str | None) -> str | None:
    if not instrument_type:
        return None
    t = instrument_type.upper()
    if t in {"SHARES", "STOCK"}:
        return "Stock"
    if t == "INDICES":
        return "Index"
    if t == "CURRENCIES":
        return "FxSpot"
    if t == "COMMODITIES":
        return "Commodity"
    return instrument_type.capitalize()


def map_positions(payload: dict) -> list[NormalizedPosition]:
    out: list[NormalizedPosition] = []
    now = datetime.now(tz=timezone.utc)
    for wrap in (payload or {}).get("positions", []):
        p = wrap.get("position") or {}
        m = wrap.get("market") or {}
        direction = (p.get("direction") or "BUY").upper()
        side = PositionSide.LONG if direction == "BUY" else PositionSide.SHORT
        qty = _to_decimal(p.get("size")) or Decimal("0")
        avg_open = _to_decimal(p.get("level"))
        bid = _to_decimal(m.get("bid"))
        offer = _to_decimal(m.get("offer"))
        mid = None
        if bid is not None and offer is not None:
            mid = (bid + offer) / Decimal("2")
        mkt_price = mid or bid or offer
        market_value = (mkt_price * qty) if (mkt_price is not None) else None
        unrealized = None
        if mkt_price is not None and avg_open is not None:
            diff = (mkt_price - avg_open) * (Decimal("1") if side == PositionSide.LONG else Decimal("-1"))
            unrealized = diff * qty
        epic = m.get("epic")
        inst_ccy = p.get("currency") or "GBP"
        out.append(
            NormalizedPosition(
                broker=BROKER,
                broker_account_id=wrap.get("accountId", ""),
                broker_position_id=str(p.get("dealId")),
                instrument_key=ig_instrument_key(epic),
                instrument_id=epic,
                symbol=epic,
                instrument_name=m.get("instrumentName"),
                asset_class=_asset_class_from_ig(m.get("instrumentType")),
                side=side,
                quantity=qty,
                avg_open_price=avg_open,
                market_price=mkt_price,
                market_value=market_value,
                cost_value=(avg_open * qty) if (avg_open is not None) else None,
                unrealized_pnl=unrealized,
                realized_pnl=None,
                instrument_currency=inst_ccy,
                pnl_currency=inst_ccy,
                snapshot_at=now,
                raw=wrap,
            )
        )
    return out


def map_orders(payload: dict) -> list[NormalizedOrder]:
    out: list[NormalizedOrder] = []
    for wrap in (payload or {}).get("workingOrders", []):
        o = wrap.get("workingOrderData") or {}
        m = wrap.get("marketData") or {}
        out.append(
            NormalizedOrder(
                broker=BROKER,
                broker_account_id=wrap.get("accountId", ""),
                broker_order_id=str(o.get("dealId")),
                symbol=m.get("epic"),
                side=(o.get("direction") or "").upper() or None,
                order_type=o.get("orderType"),
                quantity=_to_decimal(o.get("orderSize")),
                limit_price=_to_decimal(o.get("orderLevel")),
                stop_price=_to_decimal(o.get("stopDistance")),
                status=o.get("status"),
                raw=wrap,
            )
        )
    return out
