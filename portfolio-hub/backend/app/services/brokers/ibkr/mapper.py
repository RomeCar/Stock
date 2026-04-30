"""Pure IBKR Client Portal payload -> normalized domain mapper.

Kept free of httpx/db so it can be unit-tested with fixture payloads only.

Field names mirror IBKR's actual Client Portal Web API responses:
  - GET /iserver/accounts           -> list of account dicts
  - GET /portfolio/{id}/summary     -> dict of {key: {amount, currency, ...}}
  - GET /portfolio/{id}/positions/0 -> list of position dicts
  - GET /iserver/account/orders     -> {"orders": [...]}
"""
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

BROKER = "ibkr"


def _to_decimal(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


def ibkr_instrument_key(asset_class: str | None, conid: Any) -> str:
    """Stable key shaped like the other brokers: '<broker>:<asset_class>:<id>'.

    `conid` is IBKR's contract identifier — globally unique across IBKR's
    universe, so it's the right primary key for instruments.
    """
    ac = (asset_class or "UNKNOWN").strip().upper()
    return f"ibkr:{ac}:{conid}"


def _asset_class_from_ibkr(asset_class: str | None) -> str | None:
    if not asset_class:
        return None
    t = asset_class.upper()
    if t == "STK":
        return "Stock"
    if t == "OPT":
        return "Option"
    if t == "FUT":
        return "Future"
    if t == "CASH":
        return "FxSpot"
    if t == "BOND":
        return "Bond"
    if t == "FUND":
        return "Fund"
    return asset_class.capitalize()


def map_accounts(payload: list[dict] | dict) -> list[NormalizedAccount]:
    # IBKR returns a bare list; tolerate dict wrapper in case future versions wrap it.
    items: list[dict]
    if isinstance(payload, dict):
        items = payload.get("accounts") or payload.get("Data") or []
    else:
        items = payload or []
    out: list[NormalizedAccount] = []
    for a in items:
        acc_id = a.get("accountId") or a.get("id") or ""
        out.append(
            NormalizedAccount(
                broker=BROKER,
                broker_account_id=str(acc_id),
                name=a.get("displayName") or a.get("accountTitle") or a.get("accountAlias"),
                base_currency=a.get("currency", "USD"),
                account_type=a.get("type"),
                status=("active" if (a.get("tradingType") != "CLOSED") else "inactive"),
                raw=a,
            )
        )
    return out


def _summary_amount(summary: dict, *keys: str) -> Decimal | None:
    """Fetch the first available `{key: {amount: ...}}` slot from a CP summary."""
    for k in keys:
        slot = summary.get(k)
        if isinstance(slot, dict) and "amount" in slot:
            return _to_decimal(slot.get("amount"))
    return None


def _summary_currency(summary: dict, *keys: str, default: str = "USD") -> str:
    for k in keys:
        slot = summary.get(k)
        if isinstance(slot, dict) and slot.get("currency"):
            return slot["currency"]
    return default


def map_balance(account_id: str, summary: dict) -> NormalizedBalance:
    """Map a single account's portfolio summary to a NormalizedBalance.

    CP summary keys vary by account type; we look at common aliases for each
    field rather than hardcoding one variant.
    """
    return NormalizedBalance(
        broker=BROKER,
        broker_account_id=account_id,
        currency=_summary_currency(summary, "netliquidation", "totalcashvalue"),
        cash_balance=_summary_amount(summary, "totalcashvalue", "totalcashbalance"),
        available_funds=_summary_amount(summary, "availablefunds"),
        margin_used=_summary_amount(summary, "initmarginreq", "maintmarginreq"),
        margin_available=_summary_amount(summary, "excessliquidity", "availablefunds"),
        net_liquidation_value=_summary_amount(summary, "netliquidation"),
        snapshot_at=datetime.now(tz=timezone.utc),
        raw=summary,
    )


def map_positions(payload: list[dict] | dict) -> list[NormalizedPosition]:
    items: list[dict]
    if isinstance(payload, dict):
        items = payload.get("positions") or payload.get("Data") or []
    else:
        items = payload or []
    out: list[NormalizedPosition] = []
    now = datetime.now(tz=timezone.utc)
    for p in items:
        size = _to_decimal(p.get("position")) or Decimal("0")
        side = PositionSide.LONG if size >= 0 else PositionSide.SHORT
        qty = abs(size)
        conid = p.get("conid")
        asset_class = p.get("assetClass")
        ticker = p.get("ticker") or p.get("contractDesc")
        inst_ccy = p.get("currency") or "USD"
        avg_price = _to_decimal(p.get("avgPrice"))
        avg_cost = _to_decimal(p.get("avgCost"))  # total cost basis, currency-denominated
        market_price = _to_decimal(p.get("mktPrice"))
        market_value = _to_decimal(p.get("mktValue"))
        if market_value is None and market_price is not None:
            market_value = market_price * qty * (Decimal("1") if side == PositionSide.LONG else Decimal("-1"))
        cost_value = avg_cost
        if cost_value is None and avg_price is not None:
            cost_value = avg_price * qty
        out.append(
            NormalizedPosition(
                broker=BROKER,
                broker_account_id=str(p.get("acctId", "")),
                broker_position_id=f"{p.get('acctId','')}-{conid}",
                instrument_key=ibkr_instrument_key(asset_class, conid),
                instrument_id=str(conid) if conid is not None else None,
                symbol=ticker,
                instrument_name=p.get("contractDesc") or p.get("name") or ticker,
                asset_class=_asset_class_from_ibkr(asset_class),
                side=side,
                quantity=qty,
                avg_open_price=avg_price,
                market_price=market_price,
                market_value=market_value,
                cost_value=cost_value,
                unrealized_pnl=_to_decimal(p.get("unrealizedPnl")),
                realized_pnl=_to_decimal(p.get("realizedPnl")),
                instrument_currency=inst_ccy,
                pnl_currency=inst_ccy,
                snapshot_at=now,
                raw=p,
            )
        )
    return out


def map_orders(payload: dict) -> list[NormalizedOrder]:
    out: list[NormalizedOrder] = []
    for o in (payload or {}).get("orders", []):
        out.append(
            NormalizedOrder(
                broker=BROKER,
                broker_account_id=str(o.get("acctId") or o.get("account") or ""),
                broker_order_id=str(o.get("orderId") or o.get("orderid") or ""),
                symbol=o.get("ticker"),
                side=(o.get("side") or "").upper() or None,
                order_type=o.get("orderType"),
                quantity=_to_decimal(o.get("totalSize") or o.get("remainingQuantity")),
                limit_price=_to_decimal(o.get("price")),
                stop_price=_to_decimal(o.get("stop_price")),
                status=o.get("status"),
                raw=o,
            )
        )
    return out
