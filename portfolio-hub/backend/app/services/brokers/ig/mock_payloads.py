"""Realistic IG REST API fixtures for mock mode.

Shapes mirror `/accounts`, `/positions`, and `/workingorders` responses.
"""
from __future__ import annotations


IG_ACCOUNTS = {
    "accounts": [
        {
            "accountId": "IG-DEMO-A",
            "accountName": "IG Demo AUD CFD",
            "accountType": "CFD",
            "currency": "AUD",
            "status": "ENABLED",
            "balance": {
                "balance": 42100.50,
                "deposit": 42100.50,
                "profitLoss": 310.22,
                "available": 38900.00,
            },
        },
        {
            "accountId": "IG-DEMO-B",
            "accountName": "IG Demo DKK Share",
            "accountType": "SHARE",
            "currency": "DKK",
            "status": "ENABLED",
            "balance": {
                "balance": 180400.00,
                "deposit": 180400.00,
                "profitLoss": -4120.00,
                "available": 175000.00,
            },
        },
    ]
}


IG_POSITIONS = {
    "positions": [
        {
            "position": {
                "dealId": "IG-DEAL-1",
                "size": 250,
                "direction": "BUY",
                "level": 78.55,
                "currency": "AUD",
                "createdDateUTC": "2026-02-01T09:15:00",
            },
            "market": {
                "epic": "IX.D.ASX.IFA.IP",
                "instrumentName": "Australia 200 Cash",
                "instrumentType": "INDICES",
                "bid": 81.10,
                "offer": 81.15,
            },
            "accountId": "IG-DEMO-A",
        },
        {
            "position": {
                "dealId": "IG-DEAL-2",
                "size": 50,
                "direction": "SELL",
                "level": 1.2700,
                "currency": "AUD",
                "createdDateUTC": "2026-03-10T14:05:00",
            },
            "market": {
                "epic": "CS.D.GBPUSD.MINI.IP",
                "instrumentName": "GBP/USD Mini",
                "instrumentType": "CURRENCIES",
                "bid": 1.2580,
                "offer": 1.2584,
            },
            "accountId": "IG-DEMO-A",
        },
        {
            "position": {
                "dealId": "IG-DEAL-3",
                "size": 300,
                "direction": "BUY",
                "level": 112.40,
                "currency": "DKK",
                "createdDateUTC": "2026-01-18T10:30:00",
            },
            "market": {
                "epic": "KO.D.NOVOB.CASH.IP",
                "instrumentName": "Novo Nordisk B",
                "instrumentType": "SHARES",
                "bid": 118.75,
                "offer": 118.85,
            },
            "accountId": "IG-DEMO-B",
        },
    ]
}


IG_WORKING_ORDERS = {
    "workingOrders": [
        {
            "workingOrderData": {
                "dealId": "IG-ORD-1",
                "direction": "BUY",
                "orderType": "LIMIT",
                "orderSize": 100,
                "orderLevel": 77.90,
                "guaranteedStop": False,
                "createdDateUTC": "2026-04-01T12:00:00",
                "status": "OPEN",
            },
            "marketData": {
                "epic": "IX.D.ASX.IFA.IP",
                "instrumentName": "Australia 200 Cash",
                "bid": 81.10,
                "offer": 81.15,
            },
            "accountId": "IG-DEMO-A",
        }
    ]
}
