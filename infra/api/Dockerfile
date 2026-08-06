# API — FastAPI sobre python:3.12-slim.
# Contexto de build: `apps/api`. Etapas: deps → dev / builder → runtime.
# syntax=docker/dockerfile:1

ARG PYTHON_IMAGE=python:3.12-slim

# ── base ────────────────────────────────────────────────────────────────────
FROM ${PYTHON_IMAGE} AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}" \
    PYTHONPATH=/app
WORKDIR /app

# ── deps · solo dependencias de ejecución ───────────────────────────────────
# El manifiesto se copia antes que el código: un cambio en `src/` no invalida
# esta capa. El venv vive en /opt, fuera de /app, para que el montaje de código
# en dev no lo tape.
FROM base AS deps
RUN python -m venv "${VIRTUAL_ENV}"
COPY pyproject.toml ./
RUN pip install --upgrade pip && pip install .

# ── dev · añade pytest, ruff y recarga en caliente ──────────────────────────
# Sin `COPY` del código: en dev llega montado desde `compose.override.yaml`.
FROM deps AS dev
RUN pip install ".[dev]"
EXPOSE 8000
CMD ["uvicorn", "src.main:create_app", "--factory", \
     "--host", "0.0.0.0", "--port", "8000", \
     "--reload", "--reload-dir", "/app/src"]

# ── runtime · sin compiladores, sin dependencias de desarrollo, sin root ────
FROM ${PYTHON_IMAGE} AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:${PATH}" \
    PYTHONPATH=/app
WORKDIR /app

RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY --from=deps ${VIRTUAL_ENV} ${VIRTUAL_ENV}
COPY --chown=app:app src ./src

USER app
EXPOSE 8000
CMD ["uvicorn", "src.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
