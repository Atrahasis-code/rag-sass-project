# Contenedores — Docker y Compose

Aplica a `infra/`, Dockerfiles, `compose.yaml` y configuración de entornos.

## Principio

La máquina anfitriona solo necesita Docker. Ni Python, ni Node, ni Postgres instalados.
El onboarding de un desarrollador nuevo es `git clone` + `docker compose up`, nada más.

Corolario: **un comando que solo funciona fuera del contenedor no existe.** Los ejemplos de
`CLAUDE.md` van todos con `docker compose exec` por eso.

## Servicios

| Servicio | Base | Notas |
|---|---|---|
| `api` | `python:3.12-slim` | Uvicorn con `--reload` solo en dev |
| `web` | `oven/bun:1-alpine` | Next.js dev server; en prod, build standalone |
| `db` | `pgvector/pgvector:pg16` | Imagen con la extensión ya compilada |
| `redis` | `redis:7-alpine` | Caché de embeddings y cola de ingesta |
| `e2e` | `mcr.microsoft.com/playwright` | Perfil `e2e`, no arranca en `up` normal |

Usar `pgvector/pgvector` en vez de instalar la extensión sobre `postgres:16` a mano: evita un
paso de build frágil y garantiza que la versión de la extensión sea la misma en todas partes.
Contrapartida asumida: quedamos atados a sus tags, que van por detrás de los de `postgres`
oficial. Al subir de major de Postgres hay que esperar a que publiquen la imagen.

### Bun en el contenedor `web`

- Imagen `oven/bun:1-alpine`. No hace falta Node instalado aparte.
- Cachear la capa de dependencias con `bun.lock` + `package.json` antes de copiar el código.
- `bun install --frozen-lockfile` en CI y en el build de producción.
- El lockfile de Bun 1.2+ es `bun.lock`, **texto** (las versiones antiguas generaban
  `bun.lockb`, binario). Se commitea, y en los conflictos de merge no se resuelve a mano
  — se regenera con `bun install`.
- Volumen nombrado para `node_modules` (Bun sigue usando ese directorio). Montarlo desde el
  host mezcla binarios del anfitrión con los del contenedor y rompe de formas opacas.

## Dockerfiles multi-stage

Separar siempre `deps` → `builder` → `runtime`. El contenedor de producción no lleva
compiladores, ni dependencias de desarrollo, ni el código fuente de TypeScript.

- Copiar primero los manifiestos (`pyproject.toml`, `package.json`) e instalar dependencias;
  copiar el código **después**. Así un cambio en el código no invalida la capa de dependencias.
- Ejecutar como usuario no-root en la imagen final.
- `.dockerignore` con `.git`, `node_modules`, `__pycache__`, `.venv`, `.next`, `_disabled`.
- Imagen final sin secretos: nada de `ENV API_KEY=...` en el Dockerfile.

## Dev vs producción

- `compose.yaml` base + `compose.override.yaml` para dev (montajes de volumen, hot reload).
- El código se monta como volumen **solo en dev**. En producción va horneado en la imagen.
- `node_modules` y `.venv` en volúmenes nombrados, no montados desde el host: mezclar binarios
  compilados del host con los del contenedor rompe de formas difíciles de diagnosticar.
- Variables por `.env` (nunca commiteado) con un `.env.example` versionado y completo.

## Arranque y dependencias

- `depends_on` con `condition: service_healthy`, no a secas: `depends_on` sin healthcheck solo
  espera a que el contenedor arranque, no a que el servicio acepte conexiones.
- Healthcheck en `db` (`pg_isready`) y en `api` (endpoint `/health`).
- Las migraciones corren como paso explícito, no en el arranque del contenedor `api`: si dos
  réplicas arrancan a la vez, dos Alembic compitiendo por la misma base es un mal rato.

## Tests en contenedor

- Los tests corren dentro de `api` (pytest) y `web` (`bun test`), contra el `db` real del
  compose. Nunca contra SQLite: `pgvector`, los tipos de Postgres y el comportamiento
  transaccional no se replican.
- Los tests de integración del frontend salen del contenedor `web` hacia `http://api:8000`
  por la red interna del compose. Eso exige que `web` tenga `depends_on` sobre `api` con
  `condition: service_healthy`, o el primer test corre antes de que la API acepte conexiones.
- Base de datos de test separada, o esquema por worker si se paraleliza con `pytest-xdist`.
- Cada test se aísla en una transacción con rollback al terminar, en vez de recrear la base.
- E2E en el perfil `e2e`: `docker compose --profile e2e run --rm e2e`. No se levanta en el
  `up` de dev para no arrastrar una imagen de navegador de ~1 GB en cada arranque.
- CI usa el mismo `compose.yaml` que local. Si CI necesita su propio dockerfile, el entorno de
  dev ha divergido y eso es el bug.

## Datos

- Volumen nombrado para `db`. `docker compose down` **no** debe borrar datos; solo
  `down -v` lo hace, y eso se documenta.
- Semillas de desarrollo con al menos dos tenants, para que una fuga entre tenants se note
  durante el desarrollo y no en producción.

Skills: `docker-patterns`, `deployment-patterns`, `e2e-testing`.
