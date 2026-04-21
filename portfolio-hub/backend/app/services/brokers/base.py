from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Iterable

from app.schemas.domain import (
    NormalizedAccount,
    NormalizedBalance,
    NormalizedOrder,
    NormalizedPosition,
)


@dataclass
class ConnectionHealth:
    ok: bool
    message: str | None = None


class BaseBrokerClient(ABC):
    broker_name: str = "base"

    @abstractmethod
    def test_connection(self) -> ConnectionHealth: ...

    @abstractmethod
    def fetch_accounts(self) -> list[NormalizedAccount]: ...

    @abstractmethod
    def fetch_balances(self) -> list[NormalizedBalance]: ...

    @abstractmethod
    def fetch_positions(self) -> list[NormalizedPosition]: ...

    @abstractmethod
    def fetch_orders(self) -> list[NormalizedOrder]: ...

    def fetch_prices(self, instrument_keys: Iterable[str]) -> dict[str, dict]:
        """Optional: override per broker. Return {instrument_key: {bid, ask, last, mid, currency}}."""
        return {}

    def supports_streaming(self) -> bool:
        return False

    def refresh_auth_if_needed(self) -> None:
        return None
