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
from app.services.brokers.ibkr import auth, mapper, mock_payloads

logger = logging.getLogger(__name__)


class IBKRBrokerClient(BaseBrokerClient):
    """Interactive Brokers via Client Portal Web API.

    Real mode talks to the user's locally-running CP Gateway (default
    https://localhost:5000/v1/api). Mock mode returns realistic fixtures.
    Auth is intentionally hands-off — the user signs in via the gateway's
    own browser flow once per ~24h. We just check session status and tickle.
    """

    broker_name = "ibkr"

    def __init__(self, mock: bool | None = None) -> None:
        settings = get_settings()
        self._settings = settings
        self._mock = mock if mock is not None else settings.ibkr_mock_mode

    @property
    def mock_mode(self) -> bool:
        return self._mock

    # ----- HTTP plumbing -----

    def _http(self) -> httpx.Client:
        return httpx.Client(
            base_url=self._settings.ibkr_gateway_url,
            timeout=20.0,
            verify=self._settings.ibkr_verify_tls,
        )

    def _get(self, path: str) -> Any:
        with self._http() as c:
            resp = c.get(path)
            resp.raise_for_status()
            return resp.json()

    # ----- BaseBrokerClient impl -----

    def refresh_auth_if_needed(self) -> None:
        if self._mock:
            return
        auth.ensure_session()

    def test_connection(self) -> ConnectionHealth:
        if self._mock:
            return ConnectionHealth(ok=True, message="mock mode")
        try:
            status = auth.auth_status()
            if not status.authenticated:
                return ConnectionHealth(ok=False, message="IBKR gateway not authenticated")
            auth.tickle()
            return ConnectionHealth(ok=True)
        except Exception as e:  # pragma: no cover - network branch
            return ConnectionHealth(ok=False, message=str(e))

    def fetch_accounts(self) -> list[NormalizedAccount]:
        payload = mock_payloads.IBKR_ACCOUNTS if self._mock else self._get("/iserver/accounts")
        return mapper.map_accounts(payload)

    def fetch_balances(self) -> list[NormalizedBalance]:
        out: list[NormalizedBalance] = []
        if self._mock:
            for acc_id, summary in mock_payloads.IBKR_SUMMARIES.items():
                out.append(mapper.map_balance(acc_id, summary))
            return out
        accounts = self.fetch_accounts()
        # Optional account filter: when IBKR_ACCOUNT_ID is set, only fetch that one.
        target = self._settings.ibkr_account_id.strip() or None
        for acc in accounts:
            if target and acc.broker_account_id != target:
                continue
            summary = self._get(f"/portfolio/{acc.broker_account_id}/summary")
            out.append(mapper.map_balance(acc.broker_account_id, summary))
        return out

    def fetch_positions(self) -> list[NormalizedPosition]:
        all_rows: list[dict] = []
        if self._mock:
            for rows in mock_payloads.IBKR_POSITIONS.values():
                all_rows.extend(rows)
        else:
            accounts = self.fetch_accounts()
            target = self._settings.ibkr_account_id.strip() or None
            for acc in accounts:
                if target and acc.broker_account_id != target:
                    continue
                # CP positions endpoint is paginated by integer page id (~30 rows).
                # Walk pages until empty so the mapper sees the full set.
                page = 0
                while True:
                    chunk = self._get(f"/portfolio/{acc.broker_account_id}/positions/{page}")
                    if not chunk:
                        break
                    all_rows.extend(chunk)
                    if len(chunk) < 30:
                        break
                    page += 1
        return mapper.map_positions(all_rows)

    def fetch_orders(self) -> list[NormalizedOrder]:
        payload = mock_payloads.IBKR_ORDERS if self._mock else self._get("/iserver/account/orders")
        return mapper.map_orders(payload)
