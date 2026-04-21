"""init schema

Revision ID: 0001_init
Revises:
Create Date: 2026-04-20 00:00:00
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("email", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("preferred_display_currency", sa.String(8), nullable=False, server_default="EUR"),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "broker_connections",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("broker", sa.String(32), nullable=False, index=True),
        sa.Column("environment", sa.String(16), nullable=False, server_default="sim"),
        sa.Column("status", sa.String(32), nullable=False, server_default="disconnected"),
        sa.Column("broker_user_ref", sa.String(128), nullable=True),
        sa.Column("encrypted_config_json", sa.JSON, nullable=True),
        sa.Column("last_sync_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_message", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "broker_accounts",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("connection_id", sa.Integer, sa.ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("broker", sa.String(32), nullable=False),
        sa.Column("broker_account_id", sa.String(128), nullable=False),
        sa.Column("broker_account_name", sa.String(255), nullable=True),
        sa.Column("base_currency", sa.String(8), nullable=False),
        sa.Column("account_type", sa.String(64), nullable=True),
        sa.Column("status", sa.String(32), nullable=True),
        sa.Column("raw_payload_json", sa.JSON, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_broker_accounts_broker_broker_account_id", "broker_accounts", ["broker", "broker_account_id"], unique=True)

    op.create_table(
        "balances",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("connection_id", sa.Integer, sa.ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("broker", sa.String(32), nullable=False),
        sa.Column("broker_account_id", sa.String(128), nullable=False),
        sa.Column("currency", sa.String(8), nullable=False),
        sa.Column("cash_balance", sa.Numeric(20, 6), nullable=True),
        sa.Column("available_funds", sa.Numeric(20, 6), nullable=True),
        sa.Column("margin_used", sa.Numeric(20, 6), nullable=True),
        sa.Column("margin_available", sa.Numeric(20, 6), nullable=True),
        sa.Column("net_liquidation_value", sa.Numeric(20, 6), nullable=True),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("raw_payload_json", sa.JSON, nullable=True),
    )
    op.create_index("ix_balances_broker_account", "balances", ["broker", "broker_account_id"])
    op.create_index("ix_balances_snapshot_at", "balances", ["snapshot_at"])

    op.create_table(
        "positions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("connection_id", sa.Integer, sa.ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("broker", sa.String(32), nullable=False),
        sa.Column("broker_account_id", sa.String(128), nullable=False),
        sa.Column("broker_position_id", sa.String(128), nullable=False),
        sa.Column("instrument_key", sa.String(128), nullable=False, index=True),
        sa.Column("instrument_id", sa.String(128), nullable=True),
        sa.Column("symbol", sa.String(64), nullable=True),
        sa.Column("instrument_name", sa.String(255), nullable=True),
        sa.Column("asset_class", sa.String(32), nullable=True),
        sa.Column("side", sa.String(8), nullable=False),
        sa.Column("quantity", sa.Numeric(24, 8), nullable=True),
        sa.Column("avg_open_price", sa.Numeric(24, 8), nullable=True),
        sa.Column("market_price", sa.Numeric(24, 8), nullable=True),
        sa.Column("market_value", sa.Numeric(24, 8), nullable=True),
        sa.Column("cost_value", sa.Numeric(24, 8), nullable=True),
        sa.Column("unrealized_pnl", sa.Numeric(24, 8), nullable=True),
        sa.Column("realized_pnl", sa.Numeric(24, 8), nullable=True),
        sa.Column("instrument_currency", sa.String(8), nullable=False),
        sa.Column("pnl_currency", sa.String(8), nullable=True),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("raw_payload_json", sa.JSON, nullable=True),
    )
    op.create_index("ix_positions_broker_account", "positions", ["broker", "broker_account_id"])
    op.create_index("ix_positions_snapshot_at", "positions", ["snapshot_at"])
    op.create_index("ix_positions_unique", "positions", ["broker", "broker_account_id", "broker_position_id"], unique=True)

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("connection_id", sa.Integer, sa.ForeignKey("broker_connections.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("broker", sa.String(32), nullable=False),
        sa.Column("broker_account_id", sa.String(128), nullable=False),
        sa.Column("broker_order_id", sa.String(128), nullable=False),
        sa.Column("symbol", sa.String(64), nullable=True),
        sa.Column("side", sa.String(16), nullable=True),
        sa.Column("order_type", sa.String(32), nullable=True),
        sa.Column("quantity", sa.Numeric(24, 8), nullable=True),
        sa.Column("limit_price", sa.Numeric(24, 8), nullable=True),
        sa.Column("stop_price", sa.Numeric(24, 8), nullable=True),
        sa.Column("status", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("raw_payload_json", sa.JSON, nullable=True),
    )
    op.create_index("ix_orders_unique", "orders", ["broker", "broker_account_id", "broker_order_id"], unique=True)

    op.create_table(
        "fx_rates",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("base_currency", sa.String(8), nullable=False),
        sa.Column("quote_currency", sa.String(8), nullable=False),
        sa.Column("rate", sa.Numeric(24, 10), nullable=False),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("source", sa.String(32), nullable=False, server_default="mock"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_fx_rates_pair_as_of", "fx_rates", ["base_currency", "quote_currency", "as_of"])

    op.create_table(
        "portfolio_snapshots",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("display_currency", sa.String(8), nullable=False),
        sa.Column("nav_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("cash_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("gross_exposure_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("net_exposure_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("unrealized_pnl_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("realized_pnl_display_ccy", sa.Numeric(24, 6), nullable=True),
        sa.Column("snapshot_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("metadata_json", sa.JSON, nullable=True),
    )
    op.create_index("ix_portfolio_snapshots_user_at", "portfolio_snapshots", ["user_id", "snapshot_at"])

    op.create_table(
        "price_cache",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("broker", sa.String(32), nullable=False),
        sa.Column("instrument_key", sa.String(128), nullable=False, index=True),
        sa.Column("symbol", sa.String(64), nullable=True),
        sa.Column("bid", sa.Numeric(24, 8), nullable=True),
        sa.Column("ask", sa.Numeric(24, 8), nullable=True),
        sa.Column("last", sa.Numeric(24, 8), nullable=True),
        sa.Column("mid", sa.Numeric(24, 8), nullable=True),
        sa.Column("currency", sa.String(8), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_price_cache_broker_key", "price_cache", ["broker", "instrument_key"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_price_cache_broker_key", table_name="price_cache")
    op.drop_table("price_cache")
    op.drop_index("ix_portfolio_snapshots_user_at", table_name="portfolio_snapshots")
    op.drop_table("portfolio_snapshots")
    op.drop_index("ix_fx_rates_pair_as_of", table_name="fx_rates")
    op.drop_table("fx_rates")
    op.drop_index("ix_orders_unique", table_name="orders")
    op.drop_table("orders")
    op.drop_index("ix_positions_unique", table_name="positions")
    op.drop_index("ix_positions_snapshot_at", table_name="positions")
    op.drop_index("ix_positions_broker_account", table_name="positions")
    op.drop_table("positions")
    op.drop_index("ix_balances_snapshot_at", table_name="balances")
    op.drop_index("ix_balances_broker_account", table_name="balances")
    op.drop_table("balances")
    op.drop_index("ix_broker_accounts_broker_broker_account_id", table_name="broker_accounts")
    op.drop_table("broker_accounts")
    op.drop_table("broker_connections")
    op.drop_table("users")
