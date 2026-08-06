# Backend (Milestone 12.7) — FastAPI application, run via uv for the same
# dependency resolution the project already uses locally.
FROM python:3.12-slim

RUN pip install --no-cache-dir uv

WORKDIR /app

# Dependencies first, so this layer only rebuilds when they actually change.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project --no-dev

COPY src/ src/
COPY README.md ./
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:${PATH}"

# Matches FOUNDERS_COPILOT_DB_PATH's default consumer (config.py). No `VOLUME`
# instruction here — Railway's builder rejects it ("use Railway Volumes"
# instead), and docker-compose mounts a named volume at this same path without
# needing the image to declare it, so a bind/volume mount at /app/data works
# identically on both platforms either way.
ENV FOUNDERS_COPILOT_DB_PATH=/app/data/founders_copilot.db

EXPOSE 8000

# Shell form (not exec/JSON-array) so $PORT is expanded — required for hosts
# like Railway that inject a dynamic PORT and route to whatever it's set to.
# Falls back to 8000 for docker-compose / local `docker run`, which don't set it.
CMD uvicorn founders_copilot.interface.app:app --host 0.0.0.0 --port ${PORT:-8000}
