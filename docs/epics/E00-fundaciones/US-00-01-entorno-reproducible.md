# US-00-01 · Entorno reproducible con Docker Compose

**Epic** E00 · **Prioridad** Must · **Talla** L
**Bloqueada por** — · **Bloquea a** US-00-02, US-00-03, US-00-04, US-00-05

## Historia

Como **desarrollador que clona el repositorio**, quiero **levantar toda la plataforma con un
solo comando**, para **empezar a trabajar sin instalar Python, Bun, Postgres ni Redis en mi
máquina**.

## Contexto

El principio está fijado en `.claude/docs/containers.md`: la máquina anfitriona solo necesita
Docker, y un comando que solo funciona fuera del contenedor no existe. Esta historia es la que
convierte ese principio en algo ejecutable; el resto del proyecto asume que se cumple.

Las imágenes base, la elección de `pgvector/pgvector` frente a instalar la extensión a mano y
la regla de volúmenes nombrados están en ese mismo módulo y no se rediscuten aquí.

## Criterios de aceptación

- **CA-1** · Dado un clon limpio del repositorio y solo Docker instalado, cuando ejecuto
  `docker compose up`, entonces los servicios `api`, `web`, `db` y `redis` alcanzan estado
  saludable sin ningún paso manual previo salvo copiar `.env.example` a `.env`.
- **CA-2** · Dado el entorno levantado, cuando pido `GET /health` a la API, entonces responde
  `200` e incluye el estado de la conexión a Postgres y a Redis.
- **CA-3** · Dado el entorno levantado, cuando edito un archivo de `apps/api/src`, entonces
  Uvicorn recarga sin reconstruir la imagen; lo mismo al editar `apps/web/src` con Next.js.
- **CA-4** · Dado que `db` tarda en aceptar conexiones, cuando arranca `api`, entonces espera
  a `condition: service_healthy` y no arranca contra una base que todavía no acepta conexiones.
- **CA-5** · Dado el perfil por defecto, cuando ejecuto `docker compose up`, entonces el
  servicio `e2e` **no** se levanta; solo responde a `docker compose --profile e2e run --rm e2e`.
- **CA-6** · Dado que ejecuto `docker compose down` y vuelvo a `up`, entonces los datos de
  Postgres siguen ahí. Solo `down -v` los borra.
- **CA-7** · Dado el contenedor `web`, cuando inspecciono `node_modules`, entonces vive en un
  volumen nombrado y no está montado desde el host.
- **CA-8** · Dado un build de producción, cuando inspecciono la imagen final, entonces no
  contiene compiladores, dependencias de desarrollo ni secretos, y el proceso corre como
  usuario no-root.

## Alcance

**Incluye** · `compose.yaml` base, `compose.override.yaml` de dev, Dockerfiles multi-stage de
`api` y `web`, `.dockerignore`, `.env.example`, healthchecks, endpoint `/health`, esqueleto de
directorios del monorepo (`apps/api`, `apps/web`, `packages/`, `e2e/`, `infra/`).

**No incluye** · Contenido real de la API más allá de `/health` y `create_app()`. Validación de
variables de entorno (US-00-02). Migraciones (US-00-03). Despliegue a un proveedor.

## Notas técnicas

- Estructura de `apps/api` según `.claude/docs/backend.md`: `main.py` con `create_app()`,
  `core/`, `routers/`, `services/`, `repositories/`, `schemas/`, `models/`. En esta historia
  se crean vacíos salvo `main.py` y el router de `/health`.
- Imágenes: `python:3.12-slim`, `oven/bun:1-alpine`, `pgvector/pgvector:pg16`, `redis:7-alpine`,
  `mcr.microsoft.com/playwright` para el perfil `e2e`.
- Healthcheck de `db` con `pg_isready`; el de `api` apunta a `/health`.
- `web` necesita `depends_on` sobre `api` con `condition: service_healthy`, porque sus tests de
  integración salen hacia `http://api:8000` por la red interna del compose.
- Multi-stage `deps` → `builder` → `runtime`. Copiar `pyproject.toml` / `package.json` e
  instalar **antes** de copiar el código, para no invalidar la capa de dependencias en cada
  cambio.
- `bun install --frozen-lockfile` en el build; `bun.lockb` se commitea y se regenera —nunca se
  resuelve a mano— en conflictos de merge.
- Las migraciones **no** corren en el arranque de `api`: van como paso explícito.
- El código se monta como volumen solo en `compose.override.yaml`. En producción va horneado.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/test_health.py` | `/health` devuelve 200 y refleja el estado real de Postgres y Redis; con Redis caído responde degradado, no 500 |
| Integración | `apps/api/tests/integration/test_health.py` | La respuesta de `/health` respeta el sobre uniforme (se completa al cerrar US-00-04) |
| Manual documentado | `README.md` del repo | Recorrido de arranque desde clon limpio, con los comandos exactos |

El resto de CA se verifica ejecutando compose, no con tests automatizados: un test que levanta
Docker desde dentro de Docker cuesta más de lo que aporta en un proyecto de este tamaño.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] `docker compose up` desde clon limpio deja los cuatro servicios saludables
- [ ] `docker compose down` conserva los datos; `down -v` los borra y está documentado
- [ ] Recarga en caliente verificada en `api` y en `web`
- [ ] Imagen de producción sin secretos, sin dependencias de desarrollo y con usuario no-root
- [ ] `.env.example` completo y versionado; `.env` en `.gitignore`
- [ ] `code-reviewer` ejecutado
