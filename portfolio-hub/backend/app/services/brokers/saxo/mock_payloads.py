"""Realistic-looking Saxo OpenAPI fixtures for mock mode.

Field names mirror Saxo's actual portfolio endpoints so mapper tests exercise
the same code paths the live connector does.
"""
from __future__ import annotations


SAXO_ACCOUNTS = {
    "Data": [
        {
            "AccountId": "SAXO-SIM-001",
            "AccountKey": "ek|SAXO-SIM-001",
            "AccountType": "Normal",
            "ClientKey": "client-key-1",
            "Currency": "EUR",
            "DisplayName": "Saxo SIM Main EUR",
            "Active": True,
        },
        {
            "AccountId": "SAXO-SIM-002",
            "AccountKey": "ek|SAXO-SIM-002",
            "AccountType": "Normal",
            "ClientKey": "client-key-1",
            "Currency": "USD",
            "DisplayName": "Saxo SIM USD",
            "Active": True,
        },
    ]
}


SAXO_BALANCES = {
    "SAXO-SIM-001": {
        "AccountId": "SAXO-SIM-001",
        "Currency": "EUR",
        "CashBalance": 52340.55,
        "TotalValue": 148210.32,
        "NetPositionsCount": 5,
        "MarginAvailableForTrading": 95000.00,
        "MarginUtilizationPct": 8.3,
        "InitialMargin": {"MarginUtilization": 12310.00},
    },
    "SAXO-SIM-002": {
        "AccountId": "SAXO-SIM-002",
        "Currency": "USD",
        "CashBalance": 18200.00,
        "TotalValue": 64100.00,
        "NetPositionsCount": 3,
        "MarginAvailableForTrading": 40000.00,
        "MarginUtilizationPct": 3.2,
        "InitialMargin": {"MarginUtilization": 2040.00},
    },
}


SAXO_NET_POSITIONS = {
    "Data": [
        {
            "NetPositionId": "NP-SAXO-1",
            "AccountId": "SAXO-SIM-001",
            "NetPositionBase": {
                "AssetType": "Stock",
                "Uic": 211,
                "Amount": 120,  # long
                "AverageOpenPrice": 172.30,
                "InstrumentPriceCurrency": "USD",
            },
            "NetPositionView": {
                "CurrentPrice": 188.90,
                "MarketValue": 22668.00,
                "ProfitLossOnTrade": 1990.00,
                "InstrumentCurrency": "USD",
                "ExposureInInstrumentCurrency": 22668.00,
            },
            "DisplayAndFormat": {"Symbol": "AAPL:xnas", "Description": "Apple Inc."},
        },
        {
            "NetPositionId": "NP-SAXO-2",
            "AccountId": "SAXO-SIM-001",
            "NetPositionBase": {
                "AssetType": "Stock",
                "Uic": 800,
                "Amount": 60,
                "AverageOpenPrice": 333.10,
                "InstrumentPriceCurrency": "EUR",
            },
            "NetPositionView": {
                "CurrentPrice": 310.40,
                "MarketValue": 18624.00,
                "ProfitLossOnTrade": -1362.00,
                "InstrumentCurrency": "EUR",
                "ExposureInInstrumentCurrency": 18624.00,
            },
            "DisplayAndFormat": {"Symbol": "ASML:xams", "Description": "ASML Holding"},
        },
        {
            "NetPositionId": "NP-SAXO-3",
            "AccountId": "SAXO-SIM-001",
            "NetPositionBase": {
                "AssetType": "Etf",
                "Uic": 3100,
                "Amount": 250,
                "AverageOpenPrice": 88.40,
                "InstrumentPriceCurrency": "EUR",
            },
            "NetPositionView": {
                "CurrentPrice": 94.10,
                "MarketValue": 23525.00,
                "ProfitLossOnTrade": 1425.00,
                "InstrumentCurrency": "EUR",
                "ExposureInInstrumentCurrency": 23525.00,
            },
            "DisplayAndFormat": {"Symbol": "IWDA:xams", "Description": "iShares Core MSCI World"},
        },
        {
            "NetPositionId": "NP-SAXO-4",
            "AccountId": "SAXO-SIM-001",
            "NetPositionBase": {
                "AssetType": "FxSpot",
                "Uic": 21,
                "Amount": -50000,  # short EURUSD
                "AverageOpenPrice": 1.0880,
                "InstrumentPriceCurrency": "USD",
            },
            "NetPositionView": {
                "CurrentPrice": 1.0810,
                "MarketValue": -54050.00,
                "ProfitLossOnTrade": 350.00,
                "InstrumentCurrency": "USD",
                "ExposureInInstrumentCurrency": -54050.00,
            },
            "DisplayAndFormat": {"Symbol": "EURUSD", "Description": "EUR/USD"},
        },
        {
            "NetPositionId": "NP-SAXO-5",
            "AccountId": "SAXO-SIM-002",
            "NetPositionBase": {
                "AssetType": "Stock",
                "Uic": 905,
                "Amount": 30,
                "AverageOpenPrice": 402.10,
                "InstrumentPriceCurrency": "USD",
            },
            "NetPositionView": {
                "CurrentPrice": 419.50,
                "MarketValue": 12585.00,
                "ProfitLossOnTrade": 522.00,
                "InstrumentCurrency": "USD",
                "ExposureInInstrumentCurrency": 12585.00,
            },
            "DisplayAndFormat": {"Symbol": "MSFT:xnas", "Description": "Microsoft Corp"},
        },
    ]
}


SAXO_ORDERS = {
    "Data": [
        {
            "OrderId": "SAXO-ORD-1",
            "AccountId": "SAXO-SIM-001",
            "DisplayAndFormat": {"Symbol": "AAPL:xnas"},
            "BuySell": "Buy",
            "OrderType": "Limit",
            "Amount": 20,
            "Price": 180.00,
            "Status": "Working",
        }
    ]
}
