from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal

from app.services.portfolio.fx import (
    RateLookup,
    convert_money,
)


@dataclass
class FakeProvider:
    rates: dict[tuple[str, str], Decimal]

    def get_rate(self, base, quote, as_of=None):
        base = base.upper()
        quote = quote.upper()
        if base == quote:
            return RateLookup(Decimal("1"), as_of or datetime.now(timezone.utc), "identity")
        if (base, quote) in self.rates:
            return RateLookup(self.rates[(base, quote)], datetime.now(timezone.utc), "fake")
        if (quote, base) in self.rates:
            return RateLookup(Decimal("1") / self.rates[(quote, base)], datetime.now(timezone.utc), "inverse")
        return None


def test_identity_currency_pair_returns_same_amount():
    p = FakeProvider(rates={})
    out = convert_money(p, Decimal("100"), "EUR", "EUR")
    assert out.display_amount == Decimal("100.00")
    assert out.fx_rate == Decimal("1")


def test_direct_conversion_uses_rate():
    p = FakeProvider(rates={("EUR", "USD"): Decimal("1.1")})
    out = convert_money(p, Decimal("100"), "EUR", "USD")
    assert out.display_amount == Decimal("110.00")


def test_inverse_fallback_resolves_pair():
    p = FakeProvider(rates={("EUR", "USD"): Decimal("1.1")})
    out = convert_money(p, Decimal("110"), "USD", "EUR")
    assert out.display_amount == Decimal("100.00")


def test_missing_rate_returns_none_display_but_keeps_native():
    p = FakeProvider(rates={})
    out = convert_money(p, Decimal("250"), "XAU", "USD")
    assert out.native_amount == Decimal("250")
    assert out.native_currency == "XAU"
    assert out.display_amount is None
