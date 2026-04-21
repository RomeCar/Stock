from decimal import Decimal

from app.schemas.domain import PositionSide
from app.services.brokers.saxo import mapper
from app.services.brokers.saxo.mock_payloads import (
    SAXO_ACCOUNTS,
    SAXO_BALANCES,
    SAXO_NET_POSITIONS,
    SAXO_ORDERS,
)


def test_map_accounts_preserves_currency_and_raw():
    out = mapper.map_accounts(SAXO_ACCOUNTS)
    assert len(out) == 2
    acc = out[0]
    assert acc.broker == "saxo"
    assert acc.broker_account_id == "SAXO-SIM-001"
    assert acc.base_currency == "EUR"
    assert acc.raw["AccountKey"] == "ek|SAXO-SIM-001"


def test_map_balance_pulls_margin_utilization():
    bal = mapper.map_balance("SAXO-SIM-001", SAXO_BALANCES["SAXO-SIM-001"])
    assert bal.currency == "EUR"
    assert bal.cash_balance == Decimal("52340.55")
    assert bal.net_liquidation_value == Decimal("148210.32")
    assert bal.margin_used == Decimal("12310.00")


def test_map_positions_assigns_side_and_instrument_key():
    rows = mapper.map_positions(SAXO_NET_POSITIONS)
    by_id = {r.broker_position_id: r for r in rows}
    assert by_id["NP-SAXO-4"].side == PositionSide.SHORT
    assert by_id["NP-SAXO-1"].side == PositionSide.LONG
    assert by_id["NP-SAXO-1"].instrument_key == "saxo:Stock:211"
    assert by_id["NP-SAXO-4"].instrument_currency == "USD"
    # Quantity is always positive; sign is carried by `side`.
    assert by_id["NP-SAXO-4"].quantity == Decimal("50000")


def test_map_orders_captures_limit_price():
    orders = mapper.map_orders(SAXO_ORDERS)
    assert len(orders) == 1
    o = orders[0]
    assert o.side == "BUY"
    assert o.limit_price == Decimal("180.00")
    assert o.status == "Working"
