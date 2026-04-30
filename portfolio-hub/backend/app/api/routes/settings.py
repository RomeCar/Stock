from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import current_user, db_session
from app.core.config import get_settings
from app.db.models.user import User
from app.schemas.api import SettingsResponse, SettingsUpdate

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])


def _build(user: User) -> SettingsResponse:
    s = get_settings()
    mode = "mock" if s.any_mock_mode else "live"
    return SettingsResponse(
        preferred_display_currency=user.preferred_display_currency,
        supported_display_currencies=s.supported_display_currencies,
        mode=mode,
        saxo_mode="mock" if s.saxo_mock_mode else "live",
        ig_mode="mock" if s.ig_mock_mode else "live",
        ibkr_mode="mock" if s.ibkr_mock_mode else "live",
    )


@router.get("", response_model=SettingsResponse)
def get_settings_route(user: User = Depends(current_user)) -> SettingsResponse:
    return _build(user)


@router.patch("", response_model=SettingsResponse)
def patch_settings(
    body: SettingsUpdate,
    db: Session = Depends(db_session),
    user: User = Depends(current_user),
) -> SettingsResponse:
    s = get_settings()
    if body.preferred_display_currency:
        code = body.preferred_display_currency.upper()
        if code not in s.supported_display_currencies:
            raise HTTPException(status_code=400, detail=f"Unsupported currency '{code}'")
        user.preferred_display_currency = code
        db.commit()
    return _build(user)
