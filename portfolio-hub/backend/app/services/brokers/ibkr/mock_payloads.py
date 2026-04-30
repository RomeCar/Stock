"""Realistic IBKR Client Portal fixtures for mock mode.

Shapes mirror `/iserver/accounts`, `/portfolio/{id}/summary`,
`/portfolio/{id}/positions/0`, and `/iserver/account/orders` so mapper tests
exercise the same code paths the live connector does.

The mock account currencies (USD, EUR) and instrument currencies were chosen
to (a) overlap with Saxo/IG mock data so aggregation in the dashboard exercises
multi-broker grouping, and (b) include at least one short position and one
multi-currency holding so FX conversion is visibly working in demo mode.
"""
from __future__ import annotations


IBKR_ACCOUNTS = [
    {
        "id": "U1234567",
        "accountId": "U1234567",
        "accountVan": "U1234567",
        "accountTitle": "Portfolio Hub Demo USD",
        "displayName": "U1234567",
        "currency": "USD",
        "type": "INDIVIDUAL",
        "tradingType": "MARGIN",
        "ibEntity": "IBLLC-US",
    },
    {
        "id": "U7654321",
        "accountId": "U7654321",
        "accountVan": "U7654321",
        "accountTitle": "Portfolio Hub Demo EUR",
        "displayName": "U7654321",
        "currency": "EUR",
        "type": "INDIVIDUAL",
        "tradingType": "MARGIN",
        "ibEntity": "IBIE",
    },
]


# Keyed by accountId to mirror our internal flow (one summary call per account).
IBKR_SUMMARIES: dict[str, dict] = {
    "U1234567": {
        "accountcode": {"amount": 0, "currency": "USD", "value": "U1234567"},
        "netliquidation": {"amount": 142800.50, "currency": "USD", "timestamp": 0},
        "totalcashvalue": {"amount": 25400.32, "currency": "USD", "timestamp": 0},
        "availablefunds": {"amount": 95000.00, "currency": "USD", "timestamp": 0},
        "excessliquidity": {"amount": 99500.00, "currency": "USD", "timestamp": 0},
        "initmarginreq": {"amount": 8200.00, "currency": "USD", "timestamp": 0},
        "maintmarginreq": {"amount": 6100.00, "currency": "USD", "timestamp": 0},
    },
    "U7654321": {
        "accountcode": {"amount": 0, "currency": "EUR", "value": "U7654321"},
        "netliquidation": {"amount": 81250.00, "currency": "EUR", "timestamp": 0},
        "totalcashvalue": {"amount": 12000.00, "currency": "EUR", "timestamp": 0},
        "availablefunds": {"amount": 60000.00, "currency": "EUR", "timestamp": 0},
        "excessliquidity": {"amount": 64000.00, "currency": "EUR", "timestamp": 0},
        "initmarginreq": {"amount": 3100.00, "currency": "EUR", "timestamp": 0},
        "maintmarginreq": {"amount": 2300.00, "currency": "EUR", "timestamp": 0},
    },
}


# Keyed by accountId so the client iterates accounts the same way it would live.
IBKR_POSITIONS: dict[str, list[dict]] = {
    "U1234567": [
        {
            "acctId": "U1234567",
            "conid": 265598,
            "ticker": "AAPL",
            "contractDesc": "AAPL",
            "name": "APPLE INC",
            "assetClass": "STK",
            "currency": "USD",
            "position": 100,
            "avgPrice": 178.20,
            "avgCost": 17820.00,
            "mktPrice": 191.50,
            "mktValue": 19150.00,
            "unrealizedPnl": 1330.00,
            "realizedPnl": 0.00,
        },
        {
            "acctId": "U1234567",
            "conid": 76792991,
            "ticker": "TSLA",
            "contractDesc": "TSLA",
            "name": "TESLA INC",
            "assetClass": "STK",
            "currency": "USD",
            "position": -25,  # short
            "avgPrice": 252.40,
            "avgCost": -6310.00,
            "mktPrice": 241.80,
            "mktValue": -6045.00,
            "unrealizedPnl": 265.00,
            "realizedPnl": 0.00,
        },
        {
            "acctId": "U1234567",
            "conid": 12087792,
            "ticker": "EUR.USD",
            "contractDesc": "EUR.USD",
            "name": "EUR/USD",
            "assetClass": "CASH",
            "currency": "USD",
            "position": 30000,
            "avgPrice": 1.0810,
            "avgCost": 32430.00,
            "mktPrice": 1.0855,
            "mktValue": 32565.00,
            "unrealizedPnl": 135.00,
            "realizedPnl": 0.00,
        },
    ],
    "U7654321": [
        {
            "acctId": "U7654321",
            "conid": 47233789,
            "ticker": "VWCE",
            "contractDesc": "VWCE",
            "name": "VANGUARD FTSE ALL-WORLD UCITS",
            "assetClass": "STK",
            "currency": "EUR",
            "position": 200,
            "avgPrice": 118.90,
            "avgCost": 23780.00,
            "mktPrice": 124.55,
            "mktValue": 24910.00,
            "unrealizedPnl": 1130.00,
            "realizedPnl": 0.00,
        },
        {
            "acctId": "U7654321",
            "conid": 8124111,
            "ticker": "ASML",
            "contractDesc": "ASML",
            "name": "ASML HOLDING NV",
            "assetClass": "STK",
            "currency": "EUR",
            "position": 15,
            "avgPrice": 712.00,
            "avgCost": 10680.00,
            "mktPrice": 689.40,
            "mktValue": 10341.00,
            "unrealizedPnl": -339.00,
            "realizedPnl": 0.00,
        },
    ],
}


IBKR_ORDERS = {
    "orders": [
        {
            "orderId": 901234,
            "acctId": "U1234567",
            "ticker": "MSFT",
            "side": "BUY",
            "orderType": "LMT",
            "totalSize": 20,
            "price": 405.00,
            "status": "Submitted",
        }
    ]
}
