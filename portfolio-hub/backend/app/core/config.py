from __future__ import annotations

from functools import lru_cache
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    app_env: str = Field(default="local")
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    app_secret_key: str = Field(default="change_me")
    app_default_display_currency: str = Field(default="EUR")
    app_supported_display_currencies: str = Field(default="EUR,USD,AUD,DKK")

    app_admin_email: str = Field(default="admin@portfolio.local")
    app_admin_password: str = Field(default="changeme")
    jwt_secret: str = Field(default="change_me_jwt_secret_at_least_32_chars_please")
    jwt_expires_minutes: int = Field(default=60 * 24)

    database_url: str = Field(default="postgresql+psycopg://portfolio_hub:portfolio_hub@db:5432/portfolio_hub")
    redis_url: str = Field(default="redis://redis:6379/0")

    saxo_env: str = Field(default="SIM")
    saxo_client_id: str = Field(default="")
    saxo_client_secret: str = Field(default="")
    saxo_redirect_uri: str = Field(default="http://localhost:8000/api/v1/connections/saxo/callback")
    saxo_base_url: str = Field(default="https://gateway.saxobank.com")

    ig_env: str = Field(default="DEMO")
    ig_base_url: str = Field(default="https://demo-api.ig.com/gateway/deal")
    ig_api_key: str = Field(default="")
    ig_identifier: str = Field(default="")
    ig_password: str = Field(default="")
    ig_account_id: str = Field(default="")

    # Interactive Brokers via Client Portal Web API.
    # The gateway is a local Java process the user runs; default URL targets
    # the standard install. From inside Docker the backend reaches the host
    # gateway via host.docker.internal — that's why local-development docs
    # recommend overriding this in .env when running via Compose.
    # Default is empty — that's the "mock mode" signal, mirroring Saxo/IG
    # (where empty creds = mock). To go live, set IBKR_GATEWAY_URL in .env to
    # the running CP Gateway, e.g. https://localhost:5000/v1/api on the host
    # or https://host.docker.internal:5000/v1/api from inside Compose.
    ibkr_env: str = Field(default="PAPER")
    ibkr_gateway_url: str = Field(default="")
    ibkr_account_id: str = Field(default="")
    # CP Gateway uses a self-signed cert by default; set to true once you front
    # it with a real cert (e.g. behind Caddy on a Hetzner deploy).
    ibkr_verify_tls: bool = Field(default=False)
    # Explicit mock toggle. Lets the user force mock mode even when a real
    # gateway URL is configured (useful for demos / offline work).
    ibkr_force_mock: bool = Field(default=False)

    credential_encryption_key: str = Field(default="")

    @field_validator("app_default_display_currency")
    @classmethod
    def _uppercase_default(cls, v: str) -> str:
        return v.upper().strip()

    @property
    def supported_display_currencies(self) -> List[str]:
        return [c.strip().upper() for c in self.app_supported_display_currencies.split(",") if c.strip()]

    @property
    def saxo_mock_mode(self) -> bool:
        return not bool(self.saxo_client_id and self.saxo_client_secret)

    @property
    def ig_mock_mode(self) -> bool:
        return not bool(self.ig_api_key and self.ig_identifier and self.ig_password)

    @property
    def ibkr_mock_mode(self) -> bool:
        # IBKR has no creds env (the user authenticates against the gateway
        # in their browser). Mock when explicitly forced, or when the gateway
        # URL is empty. In every other case we trust the gateway exists.
        if self.ibkr_force_mock:
            return True
        return not bool(self.ibkr_gateway_url)

    @property
    def any_mock_mode(self) -> bool:
        return self.saxo_mock_mode or self.ig_mock_mode or self.ibkr_mock_mode


@lru_cache
def get_settings() -> Settings:
    return Settings()
