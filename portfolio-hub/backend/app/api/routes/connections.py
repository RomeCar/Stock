from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, db_session
from app.core.config import get_settings
from app.db.models.broker_connection import BrokerConnection
from app.db.models.user import User
from app.schemas.api import ConnectionResponse
from app.services.portfolio.sync import sync_connection

router = APIRouter(prefix="/api/v1/connections", tags=["connections"])


def _mode_for(broker: str) -> str:
    s = get_settings()
    if broker == "saxo":
        return "mock" if s.saxo_mock_mode else "live"
    if broker == "ig":
        return "mock" if s.ig_mock_mode else "live"
    if broker == "ibkr":
        return "mock" if s.ibkr_mock_mode else "live"
    return "mock"


@router.get("", response_model=list[ConnectionResponse])
def list_connections(user: User = Depends(current_user), db: Session = Depends(db_session)) -> list[ConnectionResponse]:
    rows = db.execute(select(BrokerConnection).where(BrokerConnection.user_id == user.id)).scalars().all()
    return [
        ConnectionResponse(
            id=r.id,
            broker=r.broker,
            environment=r.environment,
            status=r.status,
            broker_user_ref=r.broker_user_ref,
            last_sync_at=r.last_sync_at,
            last_success_at=r.last_success_at,
            last_error_at=r.last_error_at,
            last_error_message=r.last_error_message,
            mode=_mode_for(r.broker),
        )
        for r in rows
    ]


@router.post("/saxo/start")
def saxo_start(user: User = Depends(current_user)) -> dict:
    from app.services.brokers.saxo.auth import authorize_url
    s = get_settings()
    if s.saxo_mock_mode:
        return {"mode": "mock", "message": "Running in Saxo mock mode. No OAuth redirect needed."}
    return {"mode": "live", "authorize_url": authorize_url(state=f"user-{user.id}")}


@router.get("/saxo/callback")
def saxo_callback(code: str = Query(default=""), state: str = Query(default="")) -> dict:
    s = get_settings()
    if s.saxo_mock_mode:
        return {"ok": True, "mode": "mock"}
    from app.services.brokers.saxo.auth import exchange_code
    try:
        tokens = exchange_code(code)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Saxo token exchange failed: {e}")
    return {"ok": True, "expires_at": tokens.expires_at.isoformat()}


@router.post("/ig/connect")
def ig_connect(user: User = Depends(current_user), db: Session = Depends(db_session)) -> dict:
    s = get_settings()
    if s.ig_mock_mode:
        return {"ok": True, "mode": "mock"}
    from app.services.brokers.ig.auth import login as ig_login
    try:
        ig_login()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"IG login failed: {e}")
    return {"ok": True, "mode": "live"}


@router.post("/ibkr/connect")
def ibkr_connect(user: User = Depends(current_user)) -> dict:
    """Probe the IBKR Client Portal Gateway for an authenticated session.

    We never log the user in here — that's a manual browser step against the
    gateway. This endpoint just tells the UI whether the gateway is alive
    and the daily session is good. If the gateway is unreachable we surface
    the URL so the user knows where to point their browser.
    """
    s = get_settings()
    if s.ibkr_mock_mode:
        return {"ok": True, "mode": "mock"}
    from app.services.brokers.ibkr import auth as ibkr_auth
    try:
        status = ibkr_auth.auth_status()
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"IBKR gateway unreachable at {s.ibkr_gateway_url}: {e}",
        )
    if not status.authenticated:
        raise HTTPException(
            status_code=400,
            detail=(
                "IBKR gateway is reachable but the session is not authenticated. "
                f"Open {s.ibkr_gateway_url.replace('/v1/api', '')} in a browser, "
                "sign in, then click Reconnect."
            ),
        )
    return {"ok": True, "mode": "live", "competing": status.competing}


@router.post("/{conn_id}/refresh", response_model=ConnectionResponse)
def refresh_connection(
    conn_id: int, user: User = Depends(current_user), db: Session = Depends(db_session)
) -> ConnectionResponse:
    conn = db.get(BrokerConnection, conn_id)
    if conn is None or conn.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connection not found")
    sync_connection(db, conn)
    return ConnectionResponse(
        id=conn.id,
        broker=conn.broker,
        environment=conn.environment,
        status=conn.status,
        broker_user_ref=conn.broker_user_ref,
        last_sync_at=conn.last_sync_at,
        last_success_at=conn.last_success_at,
        last_error_at=conn.last_error_at,
        last_error_message=conn.last_error_message,
        mode=_mode_for(conn.broker),
    )


@router.delete("/{conn_id}")
def delete_connection(
    conn_id: int, user: User = Depends(current_user), db: Session = Depends(db_session)
) -> dict:
    conn = db.get(BrokerConnection, conn_id)
    if conn is None or conn.user_id != user.id:
        raise HTTPException(status_code=404, detail="Connection not found")
    db.delete(conn)
    db.commit()
    return {"ok": True}
