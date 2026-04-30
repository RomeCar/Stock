from decimal import Decimal

from app.schemas.domain import PositionSide
from app.services.brokers.ibkr import mapper
from app.services.brokers.ibkr.mock_payloads import (
    IBKR_ACCOUNTS,
    IBKR_ORDERS,
    IBKR_POSITIONS,
    IBKR_SUMMARIES,
)


def test_map_accounts_uses_id_and_currency():
    out = mapper.map_accounts(IBKR_ACCOUNTS)
    assert len(out) == 2
    by_id = {a.broker_account_id: a for a in out}
    usd = by_id["U1234567"]
    eur = by_id["U7654321"]
    assert usd.broker == "ibkr"
    assert usd.base_currency == "USD"
    assert eur.base_currency == "EUR"
    # raw payload preserved verbatim — required for audit + debugging
    assert usd.raw["accountTitle"] == "Portfolio Hub Demo USD"


def test_map_balance_pulls_amount_slots():
    bal = mapper.map_balance("U1234567", IBKR_SUMMARIES["U1234567"])
    assert bal.currency == "USD"
    assert bal.cash_balance == Decimal("25400.32")
    assert bal.net_liquidation_value == Decimal("142800.50")
    # initmarginreq is the right "margin used" alias for CP summaries
    assert bal.margin_used == Decimal("8200.00")
    # excessliquidity is preferred over availablefunds for "available" — both
    # are present in the fixture; the former is the more conservative number
    assert bal.margin_available == Decimal("99500.00")


def test_map_balance_falls_back_when_keys_missing():
    """If the summary only has totalcashbalance (no totalcashvalue), the mapper
    must still find cash via the alias list rather than returning None."""
    summary = {
        "netliquidation": {"amount": 1000.00, "currency": "USD"},
        "totalcashbalance": {"amount": 250.00, "currency": "USD"},
        "availablefunds": {"amount": 800.00, "currency": "USD"},
    }
    bal = mapper.map_balance("X", summary)
    assert bal.cash_balance == Decimal("250.00")
    assert bal.net_liquidation_value == Decimal("1000.00")
    # margin_used aliases neither key present -> None, not crash
    assert bal.margin_used is None


def test_map_positions_assigns_side_and_keeps_quantity_positive():
    rows = mapper.map_positions(
        # Flatten the per-account dict the way the live client does
        [p for ps in IBKR_POSITIONS.values() for p in ps]
    )
    by_symbol = {r.symbol: r for r in rows}
    aapl = by_symbol["AAPL"]
    tsla = by_symbol["TSLA"]
    eurusd = by_symbol["EUR.USD"]

    assert aapl.side == PositionSide.LONG
    assert aapl.quantity == Decimal("100")
    assert aapl.instrument_currency == "USD"

    # Short position: side=SHORT, quantity is the absolute value
    assert tsla.side == PositionSide.SHORT
    assert tsla.quantity == Decimal("25")

    # FX position: asset_class normalized from "CASH" -> "FxSpot" so it
    # buckets the same way Saxo's "FxSpot" positions do in aggregation
    assert eurusd.asset_class == "FxSpot"


def test_instrument_key_is_stable_and_namespaced():
    rows = mapper.map_positions(IBKR_POSITIONS["U1234567"])
    keys = {r.symbol: r.instrument_key for r in rows}
    # Format: "ibkr:<ASSET_CLASS>:<conid>" — same shape as saxo:Stock:211
    assert keys["AAPL"] == "ibkr:STK:265598"
    assert keys["EUR.USD"] == "ibkr:CASH:12087792"
    # Re-running the mapper produces identical keys (stability is the point)
    again = mapper.map_positions(IBKR_POSITIONS["U1234567"])
    assert {r.symbol: r.instrument_key for r in again} == keys


def test_map_orders_normalizes_status_and_price():
    orders = mapper.map_orders(IBKR_ORDERS)
    assert len(orders) == 1
    o = orders[0]
    assert o.broker == "ibkr"
    assert o.symbol == "MSFT"
    assert o.side == "BUY"
    assert o.limit_price == Decimal("405.00")
    assert o.status == "Submitted"
