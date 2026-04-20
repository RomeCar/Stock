# API contract

Base URL: `http://localhost:8000`. Interactive OpenAPI at `/docs`.

All endpoints except `/health`, `/api/v1/auth/login`, and `/api/v1/connections/saxo/callback` require the session cookie `access_token` (set by `/api/v1/auth/login`).

Where applicable, `display_currency` may be passed as a query param. If omitted, the user's `preferred_display_currency` is used. Unsupported values return HTTP 400.

## Health

### `GET /health`
Returns `{"status": "ok"}`.

## Auth

### `POST /api/v1/auth/login`
Body: `{ "email": "...", "password": "..." }` → sets `access_token` cookie, returns `MeResponse`.

### `POST /api/v1/auth/logout`
Clears cookie.

### `GET /api/v1/auth/me`
Returns the current user.

## Connections

### `GET /api/v1/connections`
List of `ConnectionResponse`. Includes `mode: "mock" | "live"` per broker.

### `POST /api/v1/connections/saxo/start`
Returns either `{mode: "mock"}` (no OAuth needed) or `{mode: "live", authorize_url: "..."}` for browser redirect.

### `GET /api/v1/connections/saxo/callback?code=...&state=...`
Exchanges the OAuth code (live only).

### `POST /api/v1/connections/ig/connect`
Creates an IG session (live only).

### `POST /api/v1/connections/{id}/refresh`
Immediately runs `sync_connection(...)` for the given connection. Returns updated `ConnectionResponse`.

### `DELETE /api/v1/connections/{id}`
Removes the connection (cascades to accounts/balances/positions/orders).

## Portfolio

### `GET /api/v1/portfolio/summary?display_currency=EUR`
`PortfolioSummaryResponse` — KPI strip + broker/asset-class/currency allocations + top positions + `demo_mode`.

### `GET /api/v1/portfolio/accounts?display_currency=EUR`
`AccountsResponse` — each row has `ConvertedMoney` for NAV, cash, margin-used, plus the native `base_currency`.

### `GET /api/v1/portfolio/positions?display_currency=EUR&broker=saxo&account_id=...&currency=USD&asset_class=Stock&side=LONG&search=aapl`
`PositionsResponse` — rows with `ConvertedMoney` for `market_value` / `unrealized_pnl` / `realized_pnl`, plus native `instrument_currency`, weight, and raw payload. Filters are optional.

### `GET /api/v1/portfolio/orders?display_currency=EUR`
`OrdersResponse` — open working orders from all brokers (read-only).

### `GET /api/v1/portfolio/exposure?display_currency=EUR`
`ExposureResponse` — gross/net/long/short plus breakdowns by currency, broker, asset class.

### `GET /api/v1/portfolio/allocations?group_by=broker|asset_class|currency&display_currency=EUR`
`AllocationResponse`.

### `GET /api/v1/portfolio/performance?range=1W|1M|3M|YTD|1Y&display_currency=EUR`
`PerformanceResponse` — history of `portfolio_snapshots` in the requested display currency.

### `POST /api/v1/portfolio/resync`
Triggers `sync_all_connections`. Returns `{triggered, errors}`.

## Settings

### `GET /api/v1/settings`
Returns preferred display currency, supported list, overall + per-broker `mode`.

### `PATCH /api/v1/settings`
Body: `{ "preferred_display_currency": "USD" }`. Validates against supported list.

## Response shapes

### `ConvertedMoney`
```json
{
  "native_amount": "12345.67",
  "native_currency": "USD",
  "display_amount": "11234.12",
  "display_currency": "EUR",
  "fx_rate": "0.909",
  "fx_as_of": "2026-04-20T01:00:00Z"
}
```

### Sample `GET /api/v1/portfolio/summary`
```json
{
  "kpis": {
    "display_currency": "EUR",
    "nav": "210430.55",
    "cash": "71540.12",
    "unrealized_pnl": "3055.44",
    "realized_pnl": "0",
    "gross_exposure": "138890.33",
    "net_exposure": "54220.78",
    "margin_used": "14350.00",
    "open_positions_count": 8,
    "connected_brokers_count": 2,
    "last_sync_at": "2026-04-20T01:05:00Z"
  },
  "broker_allocation":    [{"label":"saxo","amount":"81402.55","weight":0.586}, ...],
  "asset_class_allocation":[{"label":"Stock","amount":"52801.40","weight":0.380}, ...],
  "currency_allocation":  [{"label":"USD","amount":"50211.20","weight":0.361}, ...],
  "top_positions":        [{"symbol":"AAPL","broker":"saxo","side":"LONG","market_value": {...}, "weight":0.164}, ...],
  "demo_mode": true
}
```
