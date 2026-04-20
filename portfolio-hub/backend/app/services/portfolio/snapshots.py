from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models.portfolio_snapshot import PortfolioSnapshot
from app.services.portfolio.aggregator import compute_summary
from app.services.portfolio.fx import DBFxProvider


def create_snapshot(db: Session, user_id: int, display_currency: str, demo_mode: bool = False) -> PortfolioSnapshot:
    provider = DBFxProvider(db)
    summary = compute_summary(db, provider, display_currency, demo_mode=demo_mode)
    k = summary.kpis
    snap = PortfolioSnapshot(
        user_id=user_id,
        display_currency=display_currency.upper(),
        nav_display_ccy=k.nav,
        cash_display_ccy=k.cash,
        gross_exposure_display_ccy=k.gross_exposure,
        net_exposure_display_ccy=k.net_exposure,
        unrealized_pnl_display_ccy=k.unrealized_pnl,
        realized_pnl_display_ccy=k.realized_pnl,
        metadata_json={
            "open_positions_count": k.open_positions_count,
            "connected_brokers_count": k.connected_brokers_count,
            "generated_at": datetime.utcnow().isoformat(),
            "display_currency": display_currency.upper(),
        },
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap
