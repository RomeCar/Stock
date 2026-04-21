"""IG login/session handling.

Real IG auth uses POST /session (v2) with an API key + identifier + password.
The response headers include CST and X-SECURITY-TOKEN which must be echoed
back on subsequent requests. 401/EXPIRED_TOKEN responses trigger a re-login.
"""
from __future__ import annotations

from dataclasses import dataclass

import httpx

from app.core.config import get_settings


@dataclass
class IGSession:
    cst: str
    security_token: str
    account_id: str | None = None


def login() -> IGSession:
    s = get_settings()
    resp = httpx.post(
        f"{s.ig_base_url}/session",
        headers={
            "X-IG-API-KEY": s.ig_api_key,
            "Content-Type": "application/json; charset=UTF-8",
            "Accept": "application/json; charset=UTF-8",
            "Version": "2",
        },
        json={"identifier": s.ig_identifier, "password": s.ig_password},
        timeout=20.0,
    )
    resp.raise_for_status()
    cst = resp.headers.get("CST", "")
    xst = resp.headers.get("X-SECURITY-TOKEN", "")
    return IGSession(cst=cst, security_token=xst, account_id=s.ig_account_id or None)


def session_headers(session: IGSession) -> dict[str, str]:
    s = get_settings()
    h = {
        "X-IG-API-KEY": s.ig_api_key,
        "CST": session.cst,
        "X-SECURITY-TOKEN": session.security_token,
        "Accept": "application/json; charset=UTF-8",
        "Content-Type": "application/json; charset=UTF-8",
        "Version": "1",
    }
    return h
