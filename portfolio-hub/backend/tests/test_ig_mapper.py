from decimal import Decimal

from app.schemas.domain import PositionSide
from app.services.brokers.ig import mapper
from app.services.brokers.ig.mock_payloads import (
    IG_ACCOUNTS,
    IG_POSITIONS,
    IG_WORKING_ORDERS,
)


def test_ig_accounts_preserve_currency():
    out = mapper.map_accounts(IG_ACCOUNTS)
    assert {a.base_currency for a in out} == {"AUD", "DKK"}


def test_ig_balances_compute_nav_as_balance_plus_pnl():
    out = {b.broker_account_id: b for b in mapper.map_balances(IG_ACCOUNTS)}
    assert out["IG-DEMO-A"].cash_balance == Decimal("42100.50")
    # balance + profitLoss
    assert out["IG-DEMO-A"].net_liquidation_value == Decimal("42410.72")


def test_ig_positions_long_short_and_instrument_key_and_pnl():
    rows = mapper.map_positions(IG_POSITIONS)
    by_id = {r.broker_position_id: r for r in rows}
    assert by_id["IG-DEAL-1"].side == PositionSide.LONG
    assert by_id["IG-DEAL-2"].side == PositionSide.SHORT
    assert by_id["IG-DEAL-1"].instrument_key.startswith("ig:")
    # mid price mid = (81.10 + 81.15)/2 = 81.125, so unrealized = (81.125 - 78.55) * 250
    assert by_id["IG-DEAL-1"].unrealized_pnl == Decimal("643.750")


def test_ig_working_orders_mapped():
    orders = mapper.map_orders(IG_WORKING_ORDERS)
    assert len(orders) == 1
    assert orders[0].order_type == "LIMIT"
    assert orders[0].side == "BUY"
