"""IBKR Client Portal Web API session handling.

The Client Portal (CP) Gateway is a small Java process the user runs locally
(default https://localhost:5000/v1/api). The user authenticates *once per day*
in their browser; the gateway then proxies authenticated requests for us.

This module is intentionally thin — there is no token to exchange or store.
Instead we:

  1. Probe `/iserver/auth/status` to see whether the gateway has a live session.
  2. Call `/tickle` to keep the session warm (CP times out idle sessions in
     ~6 minutes; tickling resets that window).

When the session has expired (gateway returns `authenticated: false`) we
surface a clear error. Re-authenticating is a manual browser step the user
performs against the gateway directly. Trying to automate the login was
rejected during design (see docs/architecture.md "Planned next iterations"
for the IBeam alternative).
"""
from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.core.config import get_settings


@dataclass
class IBKRAuthStatus:
    authenticated: bool
    competing: bool
    connected: bool
    message: str | None = None


def _client(verify: bool = False) -> httpx.Client:
    # CP Gateway uses a self-signed cert by default; verify=False is the
    # documented local-dev setting. For a remote gateway, deploy a real cert
    # and flip this back on via the IBKR_VERIFY_TLS env knob.
    s = get_settings()
    return httpx.Client(base_url=s.ibkr_gateway_url, timeout=15.0, verify=s.ibkr_verify_tls)


def auth_status() -> IBKRAuthStatus:
    with _client() as c:
        resp = c.get("/iserver/auth/status")
        resp.raise_for_status()
        data = resp.json()
    return IBKRAuthStatus(
        authenticated=bool(data.get("authenticated")),
        competing=bool(data.get("competing")),
        connected=bool(data.get("connected")),
        message=data.get("message"),
    )


def tickle() -> None:
    """Keepalive ping. Safe to call on every sync."""
    with _client() as c:
        resp = c.post("/tickle")
        resp.raise_for_status()


def ensure_session() -> None:
    """Raise a clear error if the gateway session has lapsed.

    This is the function `IBKRBrokerClient.refresh_auth_if_needed()` calls.
    We intentionally do NOT try to log the user in — see module docstring.
    """
    status = auth_status()
    if not status.authenticated:
        raise RuntimeError(
            "IBKR Client Portal session is not authenticated. "
            "Open the gateway URL in a browser and sign in, then retry."
        )
    tickle()
