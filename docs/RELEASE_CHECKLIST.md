# Release Checklist

Milestone 12.8. Written against what actually exists today — some sections describe a real, verified procedure; others are honest placeholders for what a real production deployment still needs, marked as such rather than glossed over.

## Deployment

- [x] `docker compose up --build` starts both services (backend on `:8000`, frontend on `:3000`) — see `docker-compose.yml` and `docs/CONFIGURATION.md`. **Not verified end-to-end in this repository's development environment** (no Docker install available when this was written, per the Milestone 12.7 commit) — confirm locally before relying on it.
- [x] Backend deployed to Railway (`railway.json`, root `Dockerfile`) at `https://founders-copilot-production.up.railway.app`, backed by a Railway Volume (`founders-copilot-volume`) mounted at `/app/data`. Verified live: `/health` returns 200, and a real `POST /engagements` + `GET /engagements/{id}` round-trip confirmed the SQLite write survives on the volume. `ANTHROPIC_API_KEY` still needs to be set on the service before `/run` will work — every other endpoint is live without it (by design, `LLMProviderUnavailableError` → 503).
- [x] Frontend deployed to Vercel at `https://founders-copilot-five.vercel.app`, built with `NEXT_PUBLIC_API_BASE_URL` pointing at the Railway backend. `next.config.ts`'s Docker-only `output: "standalone"` is skipped when `process.env.VERCEL` is set — that flag otherwise breaks Vercel's own build tracing. Backend `ALLOWED_ORIGINS` is set to this URL; verified live that `/health` returns `Access-Control-Allow-Origin: https://founders-copilot-five.vercel.app` for that origin, and that the frontend itself returns 200.
- [x] CI (`.github/workflows/ci.yml`) runs backend tests, frontend build+lint, and Playwright on every push/PR — **not yet verified against a real GitHub Actions run** now that the repo has a GitHub remote (`github.com/kiran-skk/founders-copilot`); confirm the workflow actually passes before treating it as a real gate.

## Rollback

- [ ] No rollback procedure exists yet. With Docker Compose, the practical rollback today is: `git checkout <previous-tag>` then `docker compose up --build` again. There is no blue/green or zero-downtime story — acceptable for a single-user/local-first tool (ADR-007), not for anything with concurrent users.

## Backup

- [x] The Strategy Graph is a single SQLite file at `FOUNDERS_COPILOT_DB_PATH` (`founders_copilot.db` by default, or the Docker volume `founders_copilot_data`). Backing it up is copying that one file.
- [ ] No automated backup schedule exists. For a real deployment: a cron job or platform-level volume snapshot copying that file on an interval, before it's relied on for real founder data.

## Migration

- [ ] There is no schema migration tool (Alembic or equivalent). `memory/sqlite_repository.py`'s `_SCHEMA` runs `CREATE TABLE IF NOT EXISTS` on every startup — additive-only, safe for the current schema, but a genuine column change or table restructure has no migration path today. Worth adding before the schema needs to change in a way `IF NOT EXISTS` can't handle.

## Secrets

- [x] Exactly one secret exists: `ANTHROPIC_API_KEY` (`docs/CONFIGURATION.md`). Never committed — `.gitignore`/`web/.gitignore` both exclude `.env*` except the `.example` templates.
- [ ] No secrets manager (Vault, cloud provider's own) — a single env var, set directly wherever the container runs. Fine at this scale; revisit if a second real secret appears.

## Monitoring

- [x] Structured JSON logs (Milestone 12.4, `logging_config.py`) with a request ID per HTTP request and timing at the request/Planner-dispatch/agent-call layers — read via whatever the hosting platform's log aggregation is (stdout).
- [ ] No metrics/alerting system (nothing pages anyone). No uptime monitoring on `/health`. Both are real gaps for anything beyond personal/local use — logged here rather than built speculatively before there's a second user to justify them.

## Before calling a specific version "released"

- [ ] `uv run ruff check .`, `uv run mypy src`, `uv run pytest` all pass
- [ ] `npm run lint`, `npm run build`, `npm run test:e2e` all pass (in `web/`)
- [ ] `docker compose up --build` actually starts both services and `/health` responds
- [ ] `docs/roadmap.md` reflects what's actually done vs. deferred — don't let this document drift from reality
