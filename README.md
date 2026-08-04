# Founder's Copilot

AI Operating System for Go-To-Market Strategy — a multi-agent platform that takes a founder from raw product idea to an evidence-backed GTM strategy through a Planner-orchestrated pipeline of domain-expert agents reasoning over a shared, versioned Strategy Graph.

See `docs/architecture.md` for the system design, `docs/ARCHITECTURE_DECISIONS.md` for the rationale behind it, and `docs/roadmap.md` for the build plan. `CLAUDE.md` defines the working rules for this repository.

## Setup

Requires [uv](https://docs.astral.sh/uv/).

```
uv sync --dev
```

## Development

```
uv run ruff check .      # lint
uv run mypy src          # type check
uv run pytest             # tests
```
