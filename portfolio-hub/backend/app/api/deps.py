from __future__ import annotations

from typing import Iterator

from fastapi import Cookie, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import decode_token
from app.db.models.user import User
from app.db.session import SessionLocal


def db_session() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def current_user(
    db: Session = Depends(db_session),
    access_token: str | None = Cookie(default=None),
) -> User:
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    payload = decode_token(access_token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user = db.get(User, int(user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def resolved_display_currency(
    display_currency: str | None = Query(default=None),
    user: User = Depends(current_user),
) -> str:
    s = get_settings()
    supported = [c.upper() for c in s.supported_display_currencies]
    chosen = (display_currency or user.preferred_display_currency or s.app_default_display_currency).upper()
    if chosen not in supported:
        raise HTTPException(status_code=400, detail=f"Unsupported display currency '{chosen}'. Supported: {supported}")
    return chosen
