FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    CINEMOOD_ENVIRONMENT=production \
    CINEMOOD_DATABASE_PATH=/app/data/cinemood.sqlite3 \
    CINEMOOD_EMBEDDINGS_PATH=/app/data/embeddings \
    CINEMOOD_MODEL_PATH=/app/data/models/1110a243fdf4706b3f48f1d95db1a4f5529b4d41 \
    CINEMOOD_CORS_ORIGINS=["https://replace-with-vercel-origin.example"]

WORKDIR /app
COPY --from=ghcr.io/astral-sh/uv:0.9.17 /uv /uvx /bin/
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev

COPY app ./app
COPY config ./config
COPY scripts/check_health.py ./scripts/check_health.py

RUN useradd --create-home --uid 10001 cinemood
USER cinemood
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD ["/app/.venv/bin/python", "scripts/check_health.py", "--base-url", "http://127.0.0.1:8000"]
CMD ["/app/.venv/bin/uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
