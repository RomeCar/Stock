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
from app.services.brokers.ig import auth, mapper, mock_payloads

logger = logging.getLogger(__name__)


class IGBrokerClient(BaseBrokerClient):
    broker_name = "ig"

    def __init__(self, mock: bool | None = None) -> None:
        settings = get_settings()
        self._settings = settings
        self._mock = mock if mock is not None else settings.ig_mock_mode
        self._session: auth.IGSession | None = None

    @property
    def mock_mode(self) -> bool:
        return self._mock

    def refresh_auth_if_needed(self) -> None:
        if self._mock:
            return
        if self._session is None:
            self._session = auth.login()

    def _get(self, path: str, version: str = "1") -> dict[str, Any]:
        self.refresh_auth_if_needed()
        assert self._session is not None
        headers = auth.session_headers(self._session)
        headers["Version"] = version
        url = f"{self._settings.ig_base_url}{path}"
        resp = httpx.get(url, headers=headers, timeout=20.0)
        if resp.status_code == 401:
            self._session = auth.login()
            headers = auth.session_headers(self._session)
            headers["Version"] = version
            resp = httpx.get(url, headers=headers, timeout=20.0)
        resp.raise_for_status()
        return resp.json()

    def test_connection(self) -> ConnectionHealth:
        if self._mock:
            return ConnectionHealth(ok=True, message="mock mode")
        try:
            self.refresh_auth_if_needed()
            return ConnectionHealth(ok=True)
        except Exception as e:  # pragma: no cover - network branch
            return ConnectionHealth(ok=False, message=str(e))

    def fetch_accounts(self) -> list[NormalizedAccount]:
        payload = mock_payloads.IG_ACCOUNTS if self._mock else self._get("/accounts")
        return mapper.map_accounts(payload)

    def fetch_balances(self) -> list[NormalizedBalance]:
        payload = mock_payloads.IG_ACCOUNTS if self._mock else self._get("/accounts")
        return mapper.map_balances(payload)

    def fetch_positions(self) -> list[NormalizedPosition]:
        payload = mock_payloads.IG_POSITIONS if self._mock else self._get("/positions", version="2")
        return mapper.map_positions(payload)

    def fetch_orders(self) -> list[NormalizedOrder]:
        payload = mock_payloads.IG_WORKING_ORDERS if self._mock else self._get("/workingorders", version="2")
        return mapper.map_orders(payload)
