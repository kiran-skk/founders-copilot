# Founder's Copilot

AI Operating System for Go-To-Market Strategy — a multi-agent platform that takes a founder from raw product idea to an evidence-backed GTM strategy through a Planner-orchestrated pipeline of domain-expert agents reasoning over a shared, versioned Strategy Graph, exposed through an HTTP API and a Next.js frontend.

See `docs/architecture.md` for the system design, `docs/ARCHITECTURE_DECISIONS.md` for the rationale behind it, `docs/frontend_architecture.md`/`docs/web_architecture.md` for the frontend, `docs/CONFIGURATION.md` for every environment variable, and `docs/roadmap.md` for the build plan. `CLAUDE.md` defines the working rules for this repository.

## Quick start (Docker)

```
cp .env.example .env   # fill in ANTHROPIC_API_KEY if you want POST /run to work
docker compose up --build
```

API on `http://localhost:8000`, frontend on `http://localhost:3000`.

## Backend setup

Requires [uv](https://docs.astral.sh/uv/).

```
uv sync --dev
uv run uvicorn founders_copilot.interface.app:app --reload
```

### Backend development

```
uv run ruff check .      # lint
uv run mypy src          # type check
uv run pytest             # tests
```

## Frontend setup

Requires Node.js 22+ (`web/.nvmrc` pins the exact version this project develops against).

```
cd web
npm install
npm run dev
```

### Frontend development

```
npm run lint              # eslint
npm run build              # production build + typecheck
npm run test:e2e           # Playwright, against a real dev server (see web/playwright.config.ts)
```

Playwright's tests mock API responses via `page.route` — they verify frontend rendering, not the backend. The backend's own `pytest` suite is the source of truth for API behavior; run both before considering a change complete.
