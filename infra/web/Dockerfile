# Web — Next.js sobre Bun.
# Contexto de build: `apps/web`. Etapas: deps → dev / builder → runtime.
# syntax=docker/dockerfile:1

ARG BUN_IMAGE=oven/bun:1-alpine

# ── deps · node_modules resuelto desde el lockfile ──────────────────────────
# Solo los manifiestos: un cambio en `src/` no invalida esta capa.
# `--frozen-lockfile` falla si el lockfile no coincide con package.json, que es
# justo lo que se quiere en un build reproducible.
FROM ${BUN_IMAGE} AS deps
WORKDIR /app
COPY package.json bun.lock* bun.lockb* ./
RUN bun install --frozen-lockfile

# ── dev · servidor de Next con recarga en caliente ──────────────────────────
# Sin `COPY` del código: en dev llega montado desde `compose.override.yaml`, y
# `node_modules` viene de un volumen nombrado.
FROM ${BUN_IMAGE} AS dev
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1
COPY --from=deps /app/node_modules ./node_modules
EXPOSE 3000
CMD ["bun", "run", "dev"]

# ── builder · compilación standalone ────────────────────────────────────────
FROM ${BUN_IMAGE} AS builder
WORKDIR /app
ENV NEXT_TELEMETRY_DISABLED=1 \
    NODE_ENV=production
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN bun run build

# ── runtime · sin fuentes TS, sin dependencias de desarrollo, sin root ──────
FROM ${BUN_IMAGE} AS runtime
WORKDIR /app
ENV NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    PORT=3000 \
    HOSTNAME=0.0.0.0

COPY --from=builder --chown=bun:bun /app/.next/standalone ./
COPY --from=builder --chown=bun:bun /app/.next/static ./.next/static
COPY --from=builder --chown=bun:bun /app/public ./public

USER bun
EXPOSE 3000
CMD ["bun", "server.js"]
