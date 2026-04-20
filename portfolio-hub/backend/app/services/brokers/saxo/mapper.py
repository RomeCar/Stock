"""Pure Saxo payload -> normalized domain mapper.

Kept free of httpx/db so it can be unit-tested with fixture payloads only.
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

BROKER = "saxo"


def _to_decimal(v: Any) -> Decimal | None:
    if v is None:
        return None
    try:
        return Decimal(str(v))
    except Exception:
        return None


def saxo_instrument_key(asset_type: str | None, uic: Any) -> str:
    at = (asset_type or "UNKNOWN").strip()
    return f"saxo:{at}:{uic}"


def map_accounts(payload: dict) -> list[NormalizedAccount]:
    out: list[NormalizedAccount] = []
    for a in (payload or {}).get("Data", []):
        out.append(
            NormalizedAccount(
                broker=BROKER,
                broker_account_id=a["AccountId"],
                name=a.get("DisplayName"),
                base_currency=a.get("Currency", "EUR"),
                account_type=a.get("AccountType"),
                status="active" if a.get("Active", True) else "inactive",
                raw=a,
            )
        )
    return out


def map_balance(account_id: str, payload: dict) -> NormalizedBalance:
    im = (payload or {}).get("InitialMargin") or {}
    return NormalizedBalance(
        broker=BROKER,
        broker_account_id=account_id,
        currency=payload.get("Currency", "EUR"),
        cash_balance=_to_decimal(payload.get("CashBalance")),
        available_funds=_to_decimal(payload.get("MarginAvailableForTrading")),
        margin_used=_to_decimal(im.get("MarginUtilization")),
        margin_available=_to_decimal(payload.get("MarginAvailableForTrading")),
        net_liquidation_value=_to_decimal(payload.get("TotalValue")),
        snapshot_at=datetime.now(tz=timezone.utc),
        raw=payload,
    )


def map_positions(payload: dict) -> list[NormalizedPosition]:
    out: list[NormalizedPosition] = []
    now = datetime.now(tz=timezone.utc)
    for p in (payload or {}).get("Data", []):
        base = p.get("NetPositionBase") or {}
        view = p.get("NetPositionView") or {}
        fmt = p.get("DisplayAndFormat") or {}
        amount = _to_decimal(base.get("Amount")) or Decimal("0")
        side = PositionSide.LONG if amount >= 0 else PositionSide.SHORT
        qty = abs(amount)
        asset_type = base.get("AssetType")
        uic = base.get("Uic")
        inst_ccy = view.get("InstrumentCurrency") or base.get("InstrumentPriceCurrency") or "USD"
        out.append(
            NormalizedPosition(
                broker=BROKER,
                broker_account_id=p.get("AccountId", ""),
                broker_position_id=str(p.get("NetPositionId") or f"{asset_type}-{uic}-{p.get('AccountId','')}"),
                instrument_key=saxo_instrument_key(asset_type, uic),
                instrument_id=str(uic) if uic is not None else None,
                symbol=fmt.get("Symbol"),
                instrument_name=fmt.get("Description"),
                asset_class=asset_type,
                side=side,
                quantity=qty,
                avg_open_price=_to_decimal(base.get("AverageOpenPrice")),
                market_price=_to_decimal(view.get("CurrentPrice")),
                market_value=_to_decimal(view.get("MarketValue")),
                cost_value=(_to_decimal(base.get("AverageOpenPrice")) or Decimal("0")) * qty or None,
                unrealized_pnl=_to_decimal(view.get("ProfitLossOnTrade")),
                realized_pnl=None,
                instrument_currency=inst_ccy,
                pnl_currency=inst_ccy,
                snapshot_at=now,
                raw=p,
            )
        )
    return out


def map_orders(payload: dict) -> list[NormalizedOrder]:
    out: list[NormalizedOrder] = []
    for o in (payload or {}).get("Data", []):
        fmt = o.get("DisplayAndFormat") or {}
        out.append(
            NormalizedOrder(
                broker=BROKER,
                broker_account_id=o.get("AccountId", ""),
                broker_order_id=str(o["OrderId"]),
                symbol=fmt.get("Symbol"),
                side=(o.get("BuySell") or "").upper() or None,
                order_type=o.get("OrderType"),
                quantity=_to_decimal(o.get("Amount")),
                limit_price=_to_decimal(o.get("Price")),
                stop_price=_to_decimal(o.get("StopPrice")),
                status=o.get("Status"),
                raw=o,
            )
        )
    return out
