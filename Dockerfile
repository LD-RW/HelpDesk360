FROM python:3.13-slim AS deps
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN python -m pip install --no-cache-dir uv==0.11.6 && uv sync --frozen --no-dev --no-cache

FROM python:3.13-slim
WORKDIR /app
COPY --from=deps /app/.venv .venv
ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY --chown=10001:10001 manage.py .
COPY --chown=10001:10001 desk desk
COPY --chown=10001:10001 config config
USER 10001
CMD ["gunicorn","config.wsgi","--bind=0.0.0.0:8000","--workers=3","--threads=8","--timeout=30"]
