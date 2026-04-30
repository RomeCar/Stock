export type ConvertedMoney = {
  native_amount: string | number | null;
  native_currency: string;
  display_amount: string | number | null;
  display_currency: string;
  fx_rate: string | number | null;
  fx_as_of: string | null;
};

export type KpiStrip = {
  display_currency: string;
  nav: string | number;
  cash: string | number;
  unrealized_pnl: string | number;
  realized_pnl: string | number;
  gross_exposure: string | number;
  net_exposure: string | number;
  margin_used: string | number;
  open_positions_count: number;
  connected_brokers_count: number;
  last_sync_at: string | null;
};

export type AllocationSlice = { label: string; amount: string | number; weight: number };

export type TopPosition = {
  symbol: string | null;
  instrument_name: string | null;
  broker: string;
  account_id: string;
  side: "LONG" | "SHORT";
  market_value: ConvertedMoney;
  weight: number;
};

export type PortfolioSummary = {
  kpis: KpiStrip;
  broker_allocation: AllocationSlice[];
  asset_class_allocation: AllocationSlice[];
  currency_allocation: AllocationSlice[];
  top_positions: TopPosition[];
  demo_mode: boolean;
};

export type AccountRow = {
  broker: string;
  account_id: string;
  name: string | null;
  base_currency: string;
  account_type: string | null;
  status: string | null;
  nav: ConvertedMoney;
  cash: ConvertedMoney;
  margin_used: ConvertedMoney;
  open_positions_count: number;
  connection_id: number;
  connection_status: string;
  last_sync_at: string | null;
};

export type AccountsResponse = { display_currency: string; rows: AccountRow[] };

export type PositionRow = {
  id: number;
  broker: string;
  account_id: string;
  symbol: string | null;
  instrument_name: string | null;
  instrument_key: string;
  asset_class: string | null;
  side: "LONG" | "SHORT";
  quantity: string | number | null;
  avg_open_price: string | number | null;
  market_price: string | number | null;
  market_value: ConvertedMoney;
  unrealized_pnl: ConvertedMoney;
  realized_pnl: ConvertedMoney | null;
  instrument_currency: string;
  weight: number;
  snapshot_at: string;
  raw: Record<string, unknown> | null;
};

export type PositionsResponse = {
  display_currency: string;
  rows: PositionRow[];
  total_market_value: string | number;
};

export type ExposureResponse = {
  display_currency: string;
  gross_exposure: string | number;
  net_exposure: string | number;
  long_exposure: string | number;
  short_exposure: string | number;
  by_currency_gross: AllocationSlice[];
  by_currency_net: AllocationSlice[];
  by_broker_gross: AllocationSlice[];
  by_asset_class_gross: AllocationSlice[];
};

export type ConnectionRow = {
  id: number;
  broker: string;
  environment: string;
  status: string;
  broker_user_ref: string | null;
  last_sync_at: string | null;
  last_success_at: string | null;
  last_error_at: string | null;
  last_error_message: string | null;
  mode: "mock" | "live";
};

export type SettingsResponse = {
  preferred_display_currency: string;
  supported_display_currencies: string[];
  mode: "mock" | "live";
  saxo_mode: "mock" | "live";
  ig_mode: "mock" | "live";
  ibkr_mode: "mock" | "live";
};

export type PerformancePoint = { t: string; nav: string | number; pnl: string | number };
export type PerformanceResponse = {
  display_currency: string;
  range: string;
  series: PerformancePoint[];
};

export type Me = {
  id: number;
  email: string;
  preferred_display_currency: string;
  is_admin: boolean;
};
