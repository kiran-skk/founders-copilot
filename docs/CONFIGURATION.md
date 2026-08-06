# Configuration

Every environment variable the application reads, in one place — matching `src/founders_copilot/config.py`, the single module that loads them. Nothing else in the codebase should call `os.environ` directly for application configuration.

## Backend

| Variable | Default | Required | Notes |
|---|---|---|---|
| `ANTHROPIC_API_KEY` | none | Only for `POST /engagements/{id}/run` | Every other endpoint (including `/health`) works without it. A missing key surfaces as a `503` from that one endpoint specifically, not a startup failure (`interface/dependencies.py`'s `get_llm_provider`). |
| `FOUNDERS_COPILOT_DB_PATH` | `founders_copilot.db` (relative to the working directory) | No | The SQLite file backing the Strategy Graph (ADR-007). Docker Compose points this at a mounted volume so data survives container restarts. |
| `LOG_LEVEL` | `INFO` | No | Standard Python logging level name. |
| `APP_ENV` | `development` | No | Free-form; not branched on anywhere yet beyond being available for observability/log output. |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | No | Comma-separated list of browser origins allowed via CORS (`interface/app.py`). Set to the deployed frontend's origin(s) in production — e.g. `https://your-app.vercel.app`. |

Copy `.env.example` to `.env` to set these locally; `uv run uvicorn ...` and Docker Compose both pick up a `.env` file in the working directory.

## Frontend

| Variable | Default | Notes |
|---|---|---|
| `NEXT_PUBLIC_API_BASE_URL` | `http://localhost:8000` | The URL the **browser** reaches the Application API at (`web/src/lib/api.ts`). `NEXT_PUBLIC_*` variables are inlined into the client bundle at build time — changing this after `next build` requires rebuilding, it can't be swapped at container start like a normal server-side env var. |

Copy `web/.env.example` to `web/.env.local` for local development.

## Docker Compose

`docker-compose.yml` sets `FOUNDERS_COPILOT_DB_PATH` to a path inside a named volume (`founders_copilot_data`) automatically — you don't need to set it yourself. Set `ANTHROPIC_API_KEY` (and optionally `LOG_LEVEL`/`APP_ENV`) via a `.env` file next to `docker-compose.yml`, or export them before running `docker compose up`.

`NEXT_PUBLIC_API_BASE_URL` is baked into the frontend image as a build arg, defaulting to `http://localhost:8000` — correct for the common case of running both services locally via Compose and accessing them from a browser on the same machine.
