"""Saxo OAuth scaffold.

For local mock runs we never actually hit Saxo. This module exposes the
correct shape for a real deployment to wire in:

  1. /saxo/start  redirects the user to Saxo's authorization URL.
  2. Saxo redirects back to /saxo/callback with ?code=...
  3. We exchange the code for access_token + refresh_token via token_url.
  4. refresh_if_needed() uses refresh_token near expiry.

On a Hetzner VPS deployment the caller configures SAXO_CLIENT_ID /
SAXO_CLIENT_SECRET / SAXO_REDIRECT_URI and the app takes it from there.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.core.config import get_settings


@dataclass
class SaxoTokens:
    access_token: str
    refresh_token: str | None
    expires_at: datetime


def auth_base(env: str) -> str:
    env = (env or "SIM").upper()
    if env == "LIVE":
        return "https://live.logonvalidation.net"
    return "https://sim.logonvalidation.net"


def authorize_url(state: str) -> str:
    s = get_settings()
    params = {
        "response_type": "code",
        "client_id": s.saxo_client_id,
        "redirect_uri": s.saxo_redirect_uri,
        "state": state,
    }
    return f"{auth_base(s.saxo_env)}/authorize?{urlencode(params)}"


def exchange_code(code: str) -> SaxoTokens:
    s = get_settings()
    resp = httpx.post(
        f"{auth_base(s.saxo_env)}/token",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": s.saxo_redirect_uri,
            "client_id": s.saxo_client_id,
            "client_secret": s.saxo_client_secret,
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    data = resp.json()
    return _from_token_response(data)


def refresh(token: str) -> SaxoTokens:
    s = get_settings()
    resp = httpx.post(
        f"{auth_base(s.saxo_env)}/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": token,
            "client_id": s.saxo_client_id,
            "client_secret": s.saxo_client_secret,
        },
        timeout=15.0,
    )
    resp.raise_for_status()
    return _from_token_response(resp.json())


def _from_token_response(data: dict) -> SaxoTokens:
    expires_in = int(data.get("expires_in", 1200))
    return SaxoTokens(
        access_token=data["access_token"],
        refresh_token=data.get("refresh_token"),
        expires_at=datetime.now(tz=timezone.utc) + timedelta(seconds=expires_in - 30),
    )
