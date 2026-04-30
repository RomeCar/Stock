# Portfolio Hub

Local-first, Dockerized, **read-only** multi-broker portfolio aggregator. Connects to **Saxo Bank**, **IG Markets**, and **Interactive Brokers**, normalizes accounts/balances/positions/orders into a unified schema, stores snapshots in PostgreSQL, and exposes a polished dark-mode dashboard for consolidated portfolio monitoring across multiple currencies (EUR / USD / AUD / DKK).

## What it does

- Connects to Saxo, IG, and Interactive Brokers (or realistic mock payloads if credentials are missing)
- Normalizes all data into a unified internal schema
- Preserves **native** broker currencies exactly as received
- Lets you switch the **display currency** (EUR, USD, AUD, DKK) at any time, recomputed from stored native values + FX rates
- Shows overview KPIs, accounts, positions, exposure, connections, and settings
- Periodically syncs data (APScheduler) and stores historical portfolio snapshots
- Serves an OpenAPI doc at `/docs`
- Runs locally with **one command**

It is read-only by design for the MVP: no order placement, no trade execution, no browser-direct broker calls.

## Architecture

See [`docs/architecture.md`](./docs/architecture.md) for the Mermaid component diagram, sync flow, and currency model. High-level shape:

- **Brokers** are implemented behind a `BaseBrokerClient` abstraction with separate `auth.py`, `client.py`, and `mapper.py` modules. Raw payloads are always stored in `raw_payload_json` for audit.
- **FX** is a pluggable `FXRateProvider`. The bundled `DBFxProvider` reads `fx_rates` with direct-pair → inverse → EUR-pivot resolution.
- **Aggregation** is stateless: it reads native values from `balances`/`positions` and converts on demand. Display-currency changes never mutate stored data.

## Stack

**Backend:** Python 3.12 · FastAPI · SQLAlchemy 2.x · Alembic · Pydantic v2 · httpx · APScheduler · PostgreSQL · Redis · pytest

**Frontend:** Next.js 14 (App Router) · TypeScript · React 18 · Tailwind · TanStack Table · Recharts · Zustand · dark-mode default

**Infra:** Docker Compose (`db`, `redis`, `backend`, `frontend`)

## Local setup

```bash
cd portfolio-hub
cp .env.example .env
docker compose up --build
```

Once up:
- Dashboard: http://localhost:3000
- API docs:  http://localhost:8000/docs
- Default login: `admin@portfolio.local` / value of `APP_ADMIN_PASSWORD` (default `changeme`)

The first boot seeds:
- One admin user
- One Saxo SIM mock connection + one IG DEMO mock connection
- Realistic multi-currency mock accounts, balances, and positions (long + short, equity + ETF + FX)
- 91 days of mock FX rates for EUR/USD/AUD/DKK
- 90 days of historical portfolio snapshots per supported currency

## Environment variables

See [`.env.example`](.env.example) — short list:

| Var                                  | Purpose                                    |
|--------------------------------------|--------------------------------------------|
| `APP_ADMIN_EMAIL` / `APP_ADMIN_PASSWORD` | Seeded admin user on first boot         |
| `JWT_SECRET`                         | Session cookie signing key (use a long one)|
| `APP_DEFAULT_DISPLAY_CURRENCY`       | Default display currency                   |
| `APP_SUPPORTED_DISPLAY_CURRENCIES`   | Comma list of allowed display currencies   |
| `DATABASE_URL` / `REDIS_URL`         | Service URLs                               |
| `SAXO_CLIENT_ID` / `SAXO_CLIENT_SECRET` / `SAXO_REDIRECT_URI` | Saxo OAuth; leave empty for mock |
| `IG_API_KEY` / `IG_IDENTIFIER` / `IG_PASSWORD` / `IG_ACCOUNT_ID` | IG creds; leave empty for mock |
| `IBKR_GATEWAY_URL` / `IBKR_ACCOUNT_ID`                          | IBKR Client Portal Gateway URL; leave empty for mock |

## Running without Docker

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg://.../portfolio_hub"
alembic upgrade head
uvicorn app.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Mock mode

- Triggered per-broker when its credentials/gateway URL are empty (Saxo client id, IG api key, IBKR gateway url)
- A "Demo data" badge is shown in the top bar whenever any broker is mocked
- Mock payloads mirror real broker shapes so the same mappers run in both modes

## Display currency model

- All broker values are stored in **native currency** (`instrument_currency`, `base_currency`, `pnl_currency`).
- `fx_rates(base, quote, rate, as_of, source)` stores FX observations.
- API responses include a `ConvertedMoney { native_amount, native_currency, display_amount, display_currency, fx_rate, fx_as_of }` wrapper so the UI can show either or both.
- The user-selected display currency (top-bar selector) is persisted to the user row; every API call passes `?display_currency=XXX` for consistency.
- Historical `portfolio_snapshots` record the `display_currency` used and relevant `metadata_json`, so prior NAV figures remain reproducible.

## Tests

```bash
cd backend
pytest -q
```

Covers: Saxo mapper, IG mapper, instrument_key generation, FX conversion (direct/inverse/pivot), aggregator determinism, display currency switching not mutating native data, mock-mode connection status.

## Adding real Saxo credentials

1. Register an app in Saxo's developer portal and set the redirect URI to `http://localhost:8000/api/v1/connections/saxo/callback` (or your deployed URL).
2. Set `SAXO_CLIENT_ID`, `SAXO_CLIENT_SECRET`, `SAXO_REDIRECT_URI` in `.env`.
3. Pick `SAXO_ENV=SIM` or `LIVE`.
4. Restart the backend. Open **Connections → Saxo → Connect** to trigger the OAuth redirect.

## Adding real IG credentials

1. Create an IG API key in the IG web console.
2. Set `IG_API_KEY`, `IG_IDENTIFIER`, `IG_PASSWORD`, `IG_ACCOUNT_ID`, `IG_ENV=DEMO` or `LIVE`, and `IG_BASE_URL` accordingly.
3. Restart the backend. Open **Connections → IG → Connect**.

## Adding real Interactive Brokers access

IBKR uses their **Client Portal Web API**. Auth happens against a small Java gateway you run on your own machine — Portfolio Hub never sees your password.

1. Download IBKR's Client Portal Gateway and start it on the host:
   ```bash
   ./bin/run.sh root/conf.yaml
   ```
   By default it listens on `https://localhost:5000`.
2. Open `https://localhost:5000` in your browser, accept the self-signed cert, sign in with your IBKR credentials. The gateway now has an authenticated session for ~24 hours.
3. Set `IBKR_GATEWAY_URL` in `.env`:
   - Running the backend natively: `IBKR_GATEWAY_URL=https://localhost:5000/v1/api`
   - Running via Docker Compose: `IBKR_GATEWAY_URL=https://host.docker.internal:5000/v1/api`
4. Optional: pin one account with `IBKR_ACCOUNT_ID=Uxxxxxxx`. Otherwise the connector pulls every account the gateway exposes.
5. Restart the backend. Open **Connections → Interactive Brokers → Connect** — the dashboard probes the gateway and reports back. If you see a "session not authenticated" error, just sign in again at `https://localhost:5000`.

The 24-hour re-auth is an IBKR policy. If you find yourself doing it daily and want to automate the browser step, [IBeam](https://github.com/Voyz/ibeam) wraps the gateway with Selenium auto-login + 2FA push — drop it in by pointing `IBKR_GATEWAY_URL` at the IBeam container instead. No code change required.

## Known limitations

- **Read-only**: no order placement. Order endpoints are GET-only.
- **No streaming**: REST polling only. Saxo subscriptions and IG Lightstreamer are not implemented; the client surface reserves space for them (`supports_streaming()`).
- **Saxo OAuth browser flow** needs a reachable `SAXO_REDIRECT_URI`; for local testing with real creds you'll need either a loopback URI or an HTTPS tunnel.
- **Single user**: one admin account. Multi-user / RBAC is intentionally out of scope for MVP.
- **FX provider**: bundled provider is DB-backed with mocked seed rates. Plug in a live FX feed by implementing `FXRateProvider` and scheduling a fetch job.

## Next steps

- Add a Lightstreamer adapter for IG live prices
- Add Saxo portfolio subscriptions for real-time NAV
- Add a real FX rate source (ECB daily, OpenFX, etc.)
- Per-connection credential encryption using `CREDENTIAL_ENCRYPTION_KEY`

See `docs/technical-spec.md`, `docs/api-contract.md`, `docs/local-development.md` for more detail.
