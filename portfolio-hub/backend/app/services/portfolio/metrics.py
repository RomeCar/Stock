from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.db.models.portfolio_snapshot import PortfolioSnapshot
from app.schemas.api import PerformancePoint, PerformanceResponse

_RANGES = {
    "1W": timedelta(weeks=1),
    "1M": timedelta(days=30),
    "3M": timedelta(days=90),
    "YTD": None,
    "1Y": timedelta(days=365),
}


def compute_performance(
    db: Session, user_id: int, display_currency: str, range_key: str
) -> PerformanceResponse:
    range_key = range_key.upper()
    now = datetime.now(tz=timezone.utc)
    if range_key == "YTD":
        since = datetime(now.year, 1, 1, tzinfo=timezone.utc)
    else:
        delta = _RANGES.get(range_key, timedelta(days=30))
        since = now - delta
    rows = (
        db.execute(
            select(PortfolioSnapshot)
            .where(
                and_(
                    PortfolioSnapshot.user_id == user_id,
                    PortfolioSnapshot.display_currency == display_currency.upper(),
                    PortfolioSnapshot.snapshot_at >= since,
                )
            )
            .order_by(PortfolioSnapshot.snapshot_at.asc())
        )
        .scalars()
        .all()
    )
    series = [
        PerformancePoint(
            t=r.snapshot_at,
            nav=r.nav_display_ccy or Decimal("0"),
            pnl=r.unrealized_pnl_display_ccy or Decimal("0"),
        )
        for r in rows
    ]
    return PerformanceResponse(display_currency=display_currency.upper(), range=range_key, series=series)
