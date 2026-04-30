# Local development

## Prerequisites

- Docker 24+ with Compose v2
- (Optional, for no-Docker dev) Python 3.12, Node.js 20+, Postgres 16+, Redis 7+

## One-command boot (recommended)

```bash
cd portfolio-hub
cp .env.example .env
docker compose up --build
```

Wait for:
```
backend  | INFO     uvicorn.error :: Application startup complete.
```

Then:
- Open http://localhost:3000
- Log in with `admin@portfolio.local` and the password from `APP_ADMIN_PASSWORD`
- You should see KPIs, allocations, and history populated from mock data

## Running backend only

```bash
cd portfolio-hub/backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
# Point at a running Postgres (or use SQLite for quick test: DATABASE_URL=sqlite:///./dev.db)
export DATABASE_URL="postgresql+psycopg://portfolio_hub:portfolio_hub@localhost:5432/portfolio_hub"
alembic upgrade head
uvicorn app.main:app --reload
# -> http://localhost:8000/docs
```

## Running frontend only

```bash
cd portfolio-hub/frontend
npm install
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 npm run dev
# -> http://localhost:3000
```

## Running tests

```bash
cd portfolio-hub/backend
pytest -q
```

Tests are hermetic — SQLite in-memory where a DB is needed, no network calls.

## Switching display currency

1. Top-bar selector: pick EUR / USD / AUD / DKK.
2. All pages refetch using `?display_currency=XXX` and re-render.
3. Stored native values are unchanged — the positions table's "native" toggle shows the original broker values.
4. Preference is persisted to the backend (`users.preferred_display_currency`) and localStorage.

## Adding real Saxo credentials

1. Create a Saxo developer app, note the `client_id` / `client_secret`.
2. Add a redirect URI matching `SAXO_REDIRECT_URI` (default: `http://localhost:8000/api/v1/connections/saxo/callback`).
3. Populate those in `.env` and restart: `docker compose restart backend`.
4. Go to **Connections → Saxo → Connect** — you'll be redirected to Saxo, then back to the callback to complete the exchange.

## Adding real IG credentials

1. Generate an API key in your IG account.
2. Fill `IG_API_KEY`, `IG_IDENTIFIER`, `IG_PASSWORD`, `IG_ACCOUNT_ID`, `IG_ENV` and `IG_BASE_URL`.
3. Restart backend and click **Connections → IG → Connect**.

## Adding real Interactive Brokers access

IBKR auth happens against a small Java gateway you run on the host. Portfolio Hub never sees your password — it only talks to the gateway.

1. Download IBKR's Client Portal Gateway and start it: `./bin/run.sh root/conf.yaml`. Default: `https://localhost:5000`.
2. Open `https://localhost:5000`, accept the self-signed cert, sign in. The gateway now has a 24-hour authenticated session.
3. Set the gateway URL in `.env`. Two cases:
   - **Native backend (`uvicorn` outside Docker):**
     ```
     IBKR_GATEWAY_URL=https://localhost:5000/v1/api
     ```
   - **Backend in Docker Compose:** the container can't reach `localhost`. Use `host.docker.internal`:
     ```
     IBKR_GATEWAY_URL=https://host.docker.internal:5000/v1/api
     ```
4. (Optional) Pin one account: `IBKR_ACCOUNT_ID=Uxxxxxxx`. Otherwise the connector pulls every account the gateway exposes.
5. Restart backend. Click **Connections → Interactive Brokers → Connect** — Portfolio Hub probes the gateway and reports back. If the daily session has lapsed you'll see a "session not authenticated" error; sign in again at `https://localhost:5000` and click Reconnect.

The 24-hour re-auth is an IBKR policy, not ours. If it gets in your way, [IBeam](https://github.com/Voyz/ibeam) wraps the gateway with auto-login + 2FA push — drop it in by pointing `IBKR_GATEWAY_URL` at the IBeam container. No code change required.

## Reset mock data

```bash
docker compose down -v   # drops the postgres volume
docker compose up --build
```

## Common issues

- **Cannot connect to DB**: the `backend` service waits on the `db` healthcheck. If it still fails, check `POSTGRES_PASSWORD` consistency between `.env` and the running container.
- **401 on every page**: cookie wasn't set — make sure `NEXT_PUBLIC_API_BASE_URL` matches the URL the backend actually serves on (cookies are set on that origin).
- **Ports clash**: edit the `ports:` mappings in `docker-compose.yml`.

## Deployment note (Hetzner VPS)

This app is structured to deploy to a single VPS:
- Set `APP_ENV=production` so the auth cookie gets `Secure` + same-site `Lax`.
- Serve behind TLS (nginx/Caddy).
- Set a proper `APP_ADMIN_PASSWORD` and a random 32+ char `JWT_SECRET`.
- Expose only `:443` to the public; keep `db` / `redis` internal.
