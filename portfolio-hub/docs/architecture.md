# Architecture

This is the high-level picture. Module-level details live in [`technical-spec.md`](./technical-spec.md); HTTP contract lives in [`api-contract.md`](./api-contract.md). To avoid drift, this document only describes **shape** (components, data flow, cross-cutting concerns) — it does not re-list endpoints or files.

## Component view

```mermaid
flowchart LR
    subgraph Client
        Browser["Browser<br/>(desktop + mobile web)"]
    end

    subgraph Frontend["Next.js 14 (App Router)"]
        UI["Pages: overview / accounts / positions /<br/>exposure / connections / settings / login"]
        APIClient["lib/api.ts<br/>(typed fetch wrapper)"]
        Currency["lib/currency.ts<br/>(Zustand, hydrates from /settings)"]
    end

    subgraph Backend["FastAPI (Python 3.12)"]
        Routes["Routes:<br/>/auth /connections /portfolio /settings /health"]
        Aggregator["services/portfolio/aggregator<br/>summary / accounts / positions / exposure"]
        Sync["services/portfolio/sync<br/>broker-agnostic orchestrator"]
        FX["services/portfolio/fx<br/>convert_money + DBFxProvider"]
        Snapshots["services/portfolio/snapshots"]
        Scheduler["workers/scheduler<br/>APScheduler in-process"]
    end

    subgraph Adapters["services/brokers/*"]
        Base["BaseBrokerClient (ABC)"]
        Saxo["saxo/<br/>auth · client · mapper · mock"]
        IG["ig/<br/>auth · client · mapper · mock"]
        IBKR["ibkr/<br/>auth · client · mapper · mock"]
    end

    subgraph Storage
        Postgres[("PostgreSQL<br/>users, broker_connections,<br/>broker_accounts, balances,<br/>positions, orders, fx_rates,<br/>portfolio_snapshots, price_cache")]
        Redis[("Redis<br/>transient cache · job coordination")]
    end

    subgraph External["Broker APIs (server-side only)"]
        SaxoAPI["Saxo OpenAPI"]
        IGAPI["IG REST"]
        IBKRGW["IBKR Client Portal Gateway<br/>(local: https://localhost:5000)"]
    end

    Browser -->|HTTPS, httpOnly cookie| UI
    UI --> APIClient
    APIClient -->|/api/v1/*| Routes
    Currency -->|GET /api/v1/settings| Routes

    Routes --> Aggregator
    Routes --> Sync
    Aggregator --> FX
    Aggregator --> Postgres
    FX --> Postgres
    Sync --> Adapters
    Sync --> Postgres
    Snapshots --> Postgres

    Scheduler --> Sync
    Scheduler --> Snapshots
    Scheduler --> Redis

    Saxo -.implements.-> Base
    IG -.implements.-> Base
    IBKR -.implements.-> Base

    Saxo -->|httpx| SaxoAPI
    IG -->|httpx| IGAPI
    IBKR -->|httpx| IBKRGW
```

### Boundaries that matter

- **Frontend never talks to brokers directly.** All broker traffic is server-side. The browser only hits `/api/v1/*` over an httpOnly JWT cookie.
- **Adapter pattern is the single seam for adding brokers.** Routes, aggregator, sync, FX, and the scheduler are all broker-agnostic. Adding a broker = drop a folder under `services/brokers/<name>/` + register one line in `sync.client_for()`. No other code changes.
- **Single source of truth for "supported display currencies" is the backend** (`Settings.supported_display_currencies`, exposed via `GET /api/v1/settings`). Frontend hydrates from there. There is no parallel build-time env on the frontend.
- **Native vs. converted values are different shapes**, never the same field. `ConvertedMoney` carries both, plus the FX rate and `as_of` for auditability.

## Sync flow (per broker)

```mermaid
sequenceDiagram
    autonumber
    participant Sched as APScheduler
    participant Sync as sync_connection
    participant Client as BaseBrokerClient
    participant Broker as Broker API
    participant DB as PostgreSQL

    Sched->>Sync: tick (every 10 min)
    loop for each BrokerConnection
        Sync->>Client: refresh_auth_if_needed()
        Sync->>Client: fetch_accounts / balances / positions / orders
        Client->>Broker: HTTPS (httpx)
        Broker-->>Client: raw payload
        Client-->>Sync: Normalized* domain objects (raw preserved)
        Sync->>DB: upsert accounts; replace balances/positions/orders
        Sync->>DB: stamp last_sync_at + status
    end
    Note over Sync,DB: Per-connection try/except — one broker's failure<br/>never crashes the scheduler or other connections
```

## Currency model

Stored values are always native. Display values are computed on demand from `(native_amount, native_currency, display_currency, as_of)` against the `fx_rates` table.

Resolution order in `DBFxProvider`:
1. Direct pair (base → quote)
2. Inverse pair (1 / quote → base)
3. Pivot via EUR (base → EUR → quote)

Switching display currency in the UI never re-writes stored data — it just changes a query parameter on portfolio endpoints.

## Cross-cutting concerns

| Concern | Mechanism |
|---|---|
| **Auth** | bcrypt password → JWT (HS256) in httpOnly cookie. Next.js `middleware.ts` redirects unauthenticated requests to `/login`. |
| **Mock mode** | Per-broker `*_mock_mode` flag in `Settings` (auto-true when creds absent). Adapters return mock payloads; rest of the stack is unchanged. |
| **Error isolation** | Sync wraps each broker in try/except. Failures are persisted to `BrokerConnection.last_error_*` and surfaced on the Connections page. |
| **Audit trail** | Every broker-scoped row has `raw_payload_json`. `portfolio_snapshots` stores display currency + metadata at snapshot time. |
| **Read-only guardrail** | No order-placement endpoints exist. Adding one would be visible in `routes/` review. |

## Deployment topology (current)

Local-only, single-host, via Docker Compose:

```mermaid
flowchart LR
    Dev["Developer laptop"] --> Compose["docker compose"]
    Compose --> FE["frontend :3000"]
    Compose --> BE["backend :8000"]
    Compose --> PG["db :5432"]
    Compose --> RD["redis :6379"]
    BE --- PG
    BE --- RD
```

Brokers that need a local gateway (currently IBKR Client Portal Gateway) run **outside** Compose on the host, and the backend reaches them via `host.docker.internal`. This is intentional — running broker auth flows inside the same Compose network would couple credentials to the project's lifecycle in a way we don't want.

## Planned next iterations

These are intentionally **not** in scope for the current PR. Listed here so the diagram doesn't drift when they land.

1. **Public deployment** to Hetzner VPS (Caddy + HTTPS). Required precursor to mobile use.
2. **PWA manifest + service worker** on the frontend so the dashboard installs to a phone home screen with one icon. No second codebase.
3. **IBeam container** as an optional drop-in for IBKR auth, swappable via `IBKR_GATEWAY_URL`. No code change.
4. **Streaming adapters** (Saxo subscriptions, IG Lightstreamer, IBKR WebSocket). The `BaseBrokerClient.supports_streaming()` hook already reserves the seam.

## Out of scope (and why)

- **Trade execution.** MVP is read-only. Adding it is a deliberate future decision, not an incidental one.
- **Multi-tenant auth.** Single-user app; admin user is seeded. Adding orgs/teams would mean rethinking the JWT, the data model, and the UI — wrong investment for one user.
- **React Native / Capacitor mobile app.** Web + PWA covers single-user mobile access without doubling the codebase.
