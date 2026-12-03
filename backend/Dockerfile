# syntax=docker/dockerfile:1
# Ticket API — multi-stage build (Day 18).
#   build:   uv installs the locked dependencies into /app/.venv (no dev tools, no compilers left behind)
#   runtime: slim Python + the venv + app code, runs as a non-root user

FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=0
WORKDIR /app
# Dependencies first: this layer is reused until pyproject.toml / uv.lock change.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

FROM python:3.13-slim AS runtime
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data/chroma && chown -R app:app /data
WORKDIR /app
COPY --from=build /app/.venv /app/.venv
COPY --chown=app:app alembic.ini seed.py ./
COPY --chown=app:app alembic ./alembic
COPY --chown=app:app prompts ./prompts
COPY --chown=app:app app ./app
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    KB_DIR=/data/chroma \
    LOG_FORMAT=json
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
# Migrate, then serve. exec = uvicorn gets SIGTERM directly for a clean shutdown.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
