from __future__ import annotations

import logging
from typing import Any

import httpx

from app.core.config import get_settings
from app.schemas.domain import (
    NormalizedAccount,
    NormalizedBalance,
    NormalizedOrder,
    NormalizedPosition,
)
from app.services.brokers.base import BaseBrokerClient, ConnectionHealth
from app.services.brokers.saxo import mapper, mock_payloads

logger = logging.getLogger(__name__)


class SaxoBrokerClient(BaseBrokerClient):
    broker_name = "saxo"

    def __init__(self, access_token: str | None = None, mock: bool | None = None) -> None:
        settings = get_settings()
        self._settings = settings
        self._access_token = access_token
        self._mock = mock if mock is not None else settings.saxo_mock_mode

    @property
    def mock_mode(self) -> bool:
        return self._mock

    def _headers(self) -> dict[str, str]:
        if not self._access_token:
            raise RuntimeError("Saxo access token missing; cannot call live API.")
        return {"Authorization": f"Bearer {self._access_token}"}

    def _get(self, path: str) -> dict[str, Any]:
        url = f"{self._settings.saxo_base_url}{path}"
        resp = httpx.get(url, headers=self._headers(), timeout=20.0)
        resp.raise_for_status()
        return resp.json()

    def test_connection(self) -> ConnectionHealth:
        if self._mock:
            return ConnectionHealth(ok=True, message="mock mode")
        try:
            self._get("/openapi/port/v1/users/me")
            return ConnectionHealth(ok=True)
        except Exception as e:  # pragma: no cover - network branch
            return ConnectionHealth(ok=False, message=str(e))

    def fetch_accounts(self) -> list[NormalizedAccount]:
        payload = mock_payloads.SAXO_ACCOUNTS if self._mock else self._get("/openapi/port/v1/accounts/me")
        return mapper.map_accounts(payload)

    def fetch_balances(self) -> list[NormalizedBalance]:
        out: list[NormalizedBalance] = []
        if self._mock:
            for acc_id, payload in mock_payloads.SAXO_BALANCES.items():
                out.append(mapper.map_balance(acc_id, payload))
            return out
        accounts = self.fetch_accounts()
        for acc in accounts:
            payload = self._get(f"/openapi/port/v1/balances?AccountKey={acc.broker_account_id}")
            out.append(mapper.map_balance(acc.broker_account_id, payload))
        return out

    def fetch_positions(self) -> list[NormalizedPosition]:
        payload = mock_payloads.SAXO_NET_POSITIONS if self._mock else self._get("/openapi/port/v1/netpositions/me")
        return mapper.map_positions(payload)

    def fetch_orders(self) -> list[NormalizedOrder]:
        payload = mock_payloads.SAXO_ORDERS if self._mock else self._get("/openapi/port/v1/orders/me")
        return mapper.map_orders(payload)
