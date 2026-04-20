"""FX conversion layer.

Invariants:
- Native stored values are never mutated.
- Display values are computed on demand from (native_amount, native_currency, display_currency, as_of).
- Missing direct pairs resolve via inverse, then through EUR pivot.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Iterable, Protocol

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.db.models.fx_rate import FxRate
from app.schemas.domain import ConvertedMoney

PIVOT = "EUR"


@dataclass(frozen=True)
class RateLookup:
    rate: Decimal
    as_of: datetime
    source: str


class FXRateProvider(Protocol):
    def get_rate(self, base: str, quote: str, as_of: datetime | None = None) -> RateLookup | None: ...


class DBFxProvider:
    """FX provider that reads from the `fx_rates` table.

    Resolution order:
      1) direct pair (base -> quote)
      2) inverse pair (quote -> base), returning 1/rate
      3) pivot via EUR (base -> EUR -> quote)
    Rates are snapped to the newest row whose `as_of <= target`.
    """

    def __init__(self, db: Session) -> None:
        self.db = db

    def _direct(self, base: str, quote: str, target: datetime) -> RateLookup | None:
        stmt = (
            select(FxRate)
            .where(and_(FxRate.base_currency == base, FxRate.quote_currency == quote, FxRate.as_of <= target))
            .order_by(FxRate.as_of.desc())
            .limit(1)
        )
        row = self.db.execute(stmt).scalar_one_or_none()
        if row is None:
            # Fallback: newest ever rate for the pair (useful when seed data sits in the past/future).
            stmt2 = (
                select(FxRate)
                .where(and_(FxRate.base_currency == base, FxRate.quote_currency == quote))
                .order_by(FxRate.as_of.desc())
                .limit(1)
            )
            row = self.db.execute(stmt2).scalar_one_or_none()
        if row is None:
            return None
        return RateLookup(rate=Decimal(row.rate), as_of=row.as_of, source=row.source)

    def get_rate(self, base: str, quote: str, as_of: datetime | None = None) -> RateLookup | None:
        base = base.upper()
        quote = quote.upper()
        if base == quote:
            return RateLookup(rate=Decimal("1"), as_of=as_of or datetime.now(tz=timezone.utc), source="identity")
        target = as_of or datetime.now(tz=timezone.utc)
        direct = self._direct(base, quote, target)
        if direct is not None:
            return direct
        inverse = self._direct(quote, base, target)
        if inverse is not None and inverse.rate != 0:
            return RateLookup(rate=Decimal("1") / inverse.rate, as_of=inverse.as_of, source=f"inverse:{inverse.source}")
        if base != PIVOT and quote != PIVOT:
            b2p = self._direct(base, PIVOT, target) or self._invert(self._direct(PIVOT, base, target))
            p2q = self._direct(PIVOT, quote, target) or self._invert(self._direct(quote, PIVOT, target))
            if b2p and p2q:
                return RateLookup(
                    rate=b2p.rate * p2q.rate,
                    as_of=min(b2p.as_of, p2q.as_of),
                    source=f"pivot:{PIVOT}",
                )
        return None

    @staticmethod
    def _invert(lookup: RateLookup | None) -> RateLookup | None:
        if lookup is None or lookup.rate == 0:
            return None
        return RateLookup(rate=Decimal("1") / lookup.rate, as_of=lookup.as_of, source=f"inverse:{lookup.source}")


def convert_money(
    provider: FXRateProvider,
    amount: Decimal | None,
    from_ccy: str,
    to_ccy: str,
    as_of: datetime | None = None,
) -> ConvertedMoney:
    from_ccy = (from_ccy or "").upper()
    to_ccy = (to_ccy or "").upper()
    if amount is None:
        return ConvertedMoney(
            native_amount=None, native_currency=from_ccy, display_amount=None,
            display_currency=to_ccy, fx_rate=None, fx_as_of=None,
        )
    lookup = provider.get_rate(from_ccy, to_ccy, as_of)
    if lookup is None:
        return ConvertedMoney(
            native_amount=amount, native_currency=from_ccy, display_amount=None,
            display_currency=to_ccy, fx_rate=None, fx_as_of=None,
        )
    return ConvertedMoney(
        native_amount=amount,
        native_currency=from_ccy,
        display_amount=(amount * lookup.rate).quantize(Decimal("0.01")),
        display_currency=to_ccy,
        fx_rate=lookup.rate,
        fx_as_of=lookup.as_of,
    )


def convert_position_valuation(
    provider: FXRateProvider,
    market_value: Decimal | None,
    unrealized_pnl: Decimal | None,
    realized_pnl: Decimal | None,
    instrument_currency: str,
    pnl_currency: str | None,
    display_currency: str,
    as_of: datetime | None = None,
) -> dict[str, ConvertedMoney]:
    pnl_ccy = pnl_currency or instrument_currency
    return {
        "market_value": convert_money(provider, market_value, instrument_currency, display_currency, as_of),
        "unrealized_pnl": convert_money(provider, unrealized_pnl, pnl_ccy, display_currency, as_of),
        "realized_pnl": convert_money(provider, realized_pnl, pnl_ccy, display_currency, as_of),
    }


def convert_balance_valuation(
    provider: FXRateProvider,
    cash: Decimal | None,
    nav: Decimal | None,
    margin_used: Decimal | None,
    currency: str,
    display_currency: str,
    as_of: datetime | None = None,
) -> dict[str, ConvertedMoney]:
    return {
        "cash": convert_money(provider, cash, currency, display_currency, as_of),
        "nav": convert_money(provider, nav, currency, display_currency, as_of),
        "margin_used": convert_money(provider, margin_used, currency, display_currency, as_of),
    }


def validate_display_currency(code: str, supported: Iterable[str]) -> str:
    code = (code or "").upper()
    sup = [s.upper() for s in supported]
    if code not in sup:
        raise ValueError(f"Unsupported display currency '{code}'. Supported: {sup}")
    return code
