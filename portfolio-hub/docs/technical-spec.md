# Technical spec

## Overview

Portfolio Hub is a local-first, Dockerized, read-only portfolio aggregator with a FastAPI backend, PostgreSQL storage, Redis cache, and a Next.js dashboard. It supports multi-broker connections (Saxo, IG) and true multi-currency portfolios with EUR / USD / AUD / DKK display currencies.

## Core architectural invariants

1. **Native values never mutated.** Every money field is stored as `(amount, currency)`. Display-currency amounts are computed on demand.
2. **Raw broker payloads preserved.** Every broker-scoped table carries a `raw_payload_json` column.
3. **Broker-agnostic sync.** `sync_connection()` is a single generic orchestrator that dispatches via `BaseBrokerClient`.
4. **Read-only.** No trade or order placement code paths exist anywhere.
5. **Deterministic aggregation.** Given the same native data and FX table, aggregation is reproducible.
6. **Auditable snapshots.** Historical `portfolio_snapshots` record display currency and calculation metadata.

## Module map

### Backend

| Path | Responsibility |
|------|----------------|
| `app/main.py` | App factory, lifespan (startup seed + scheduler), CORS, router includes |
| `app/core/config.py` | `Settings` (Pydantic), computes `saxo_mock_mode` / `ig_mock_mode` flags |
| `app/core/security.py` | bcrypt hashing, JWT (HS256, cookie), `create_access_token` / `decode_token` |
| `app/db/session.py` | SQLAlchemy engine + `SessionLocal` |
| `app/db/models/` | One file per table (`User`, `BrokerConnection`, ...) |
| `app/schemas/domain.py` | `NormalizedAccount/Balance/Position/Order`, `ConvertedMoney` |
| `app/schemas/api.py` | API request/response Pydantic models |
| `app/services/brokers/base.py` | `BaseBrokerClient` ABC |
| `app/services/brokers/saxo/{auth,client,mapper,mock_payloads}.py` | Saxo adapter |
| `app/services/brokers/ig/{auth,client,mapper,mock_payloads}.py` | IG adapter |
| `app/services/brokers/ibkr/{auth,client,mapper,mock_payloads}.py` | Interactive Brokers adapter (Client Portal Web API) |
| `app/services/portfolio/fx.py` | FX provider interface + DB-backed impl + converters |
| `app/services/portfolio/aggregator.py` | `compute_summary/exposure/accounts/positions` |
| `app/services/portfolio/metrics.py` | Snapshot-driven performance series |
| `app/services/portfolio/snapshots.py` | `create_snapshot` |
| `app/services/portfolio/sync.py` | `sync_connection`, per-broker error isolation |
| `app/services/portfolio/seed.py` | First-boot mock seed (admin + FX + connections + snapshots) |
| `app/workers/scheduler.py` | APScheduler in-process jobs |
| `app/api/routes/*.py` | Route modules: health, auth, connections, portfolio, settings |
| `migrations/versions/0001_init.py` | Alembic initial schema |

### Frontend

| Path | Responsibility |
|------|----------------|
| `src/app/layout.tsx` | Root dark-mode layout |
| `src/app/(page)/page.tsx` | Thin page shims delegating to feature clients |
| `src/middleware.ts` | Cookie-based auth gate redirecting to `/login` |
| `src/components/layout/{Shell,Sidebar,Topbar}.tsx` | App chrome |
| `src/components/cards/{KpiCard,ChartCard,StatusBadge}.tsx` | Reusable primitives |
| `src/components/charts/{AllocationPie,PortfolioHistoryLine,CurrencyExposureBar}.tsx` | Recharts wrappers |
| `src/components/tables/PositionsTable.tsx` | TanStack Table positions view with native/display/both toggle |
| `src/components/currency/DisplayCurrencySelector.tsx` | Global top-bar currency selector |
| `src/components/status/DemoBadge.tsx` | Demo-data badge |
| `src/features/{overview,accounts,positions,exposure,connections,settings}/*` | Page feature clients |
| `src/lib/api.ts` | `fetch` wrapper with cookies + base URL |
| `src/lib/types.ts` | TS types mirroring backend responses |
| `src/lib/format.ts` | `Intl`-based money/number/date formatters |
| `src/lib/currency.ts` | Zustand store, persisted to localStorage, synced via `/api/v1/settings` |

## Data flow

### Sync lifecycle

```
APScheduler (every 10m) ──▶ sync_connections_job
                              │
                              ▼
                      for each BrokerConnection
                              │
       ┌──────────────────────┴──────────────────────┐
       ▼                                             ▼
 SaxoBrokerClient                             IGBrokerClient
       │                                             │
       ▼                                             ▼
 fetch accounts / balances / positions / orders  (same)
       │                                             │
       ▼                                             ▼
 mapper.map_*() ─▶ Normalized* (Pydantic)      (same)
       │                                             │
       └──────────────┬──────────────────────────────┘
                      ▼
            sync._upsert/_replace (DB)
                      │
                      ▼
        update connection status + timestamps
```

Per-broker try/except isolation: a single broker failure never halts the scheduler or other brokers.

### Display currency flow

```
UI top-bar selector ──▶ Zustand store ──▶ PATCH /api/v1/settings
                                                │
                                                ▼
                                       users.preferred_display_currency
                                                │
                                                ▼
 page fetch(?display_currency=XXX) ──▶ resolved_display_currency dep
                                                │
                                                ▼
                                  aggregator.compute_* (native → display)
                                                │
                                                ▼
                                        ConvertedMoney in response
                                                │
                                                ▼
                        UI renders native + display in positions table, etc.
```

## Security

- Password hashes: bcrypt via `passlib`
- Session: JWT HS256 in HttpOnly cookie; `Secure` enabled outside `APP_ENV=local`
- CORS: restricted to `http://localhost:3000` for dev; tighten in production
- Broker credentials live in backend `.env`; never sent to the frontend. The `CREDENTIAL_ENCRYPTION_KEY` placeholder is reserved for at-rest encryption of per-connection secrets.
