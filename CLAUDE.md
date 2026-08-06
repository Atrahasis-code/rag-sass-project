# analytics-saas-rag-platform

SaaS de analítica multi-tenant con asistente de IA (RAG) e interfaz de chat.

## Stack

- **Backend** — Python · FastAPI · Pydantic v2 · SQLAlchemy async
- **Datos** — PostgreSQL + `pgvector` · Redis
- **Frontend** — Next.js (App Router) · React · TypeScript · shadcn/ui · Tailwind · **Bun**
- **Gráficos** — Recharts · Tremor · **Chat** — streaming SSE, estilo ChatGPT
- **Ejecución** — todo en contenedores, orquestado con Docker Compose

## Estructura y ubicación de los tests

```
apps/api/          FastAPI
  src/
  tests/           pytest · unit/ e integration/, espejo del árbol de src/
apps/web/          Next.js · runner nativo de Bun (`bun test`)
  src/
    **/*.test.tsx  unitarios · Testing Library, junto al componente que prueba
  tests/integration/  contra la API real del compose, sin mocks de red
packages/          código compartido · tests junto al fuente
e2e/               Playwright · flujos críticos que cruzan servicios
infra/             Dockerfiles, compose y config de entornos
```

**Ningún cambio se da por terminado sin su test en el sitio que le corresponde.** Backend en
`tests/` espejando el módulo, frontend junto al componente, recorrido de usuario en `e2e/`.
Los tests de fuga entre tenants van en `apps/api/tests/integration/`.

## Contenedores

Nada se instala en la máquina anfitriona: Python, Bun, Postgres y Redis viven en contenedores.
Si algo funciona solo en tu máquina, el contenedor está mal definido.

| Servicio | Contiene |
|---|---|
| `api` | FastAPI con recarga en caliente en dev |
| `web` | Next.js con recarga en caliente en dev |
| `db` | PostgreSQL con la extensión `pgvector` |
| `redis` | Caché y colas de ingesta |
| `e2e` | Playwright (perfil aparte, no se levanta en dev) |

Los tests corren **dentro** de los contenedores, contra la misma versión de Postgres que usa
dev — nunca contra SQLite ni una base local. Detalle en `.claude/docs/containers.md`.

## Invariantes no negociables

1. **Aislamiento por tenant** — toda query y todo filtro vectorial lleva `tenant_id`. Una
   query sin él es un bug de seguridad, no de estilo.
2. **Citas siempre** — toda respuesta del asistente devuelve sus fuentes con `source_id`.
3. **Sin resultados no se inventa** — si el retrieval no supera el umbral, se dice.
4. **Sobre de respuesta uniforme** — `{ success, data, error, meta: {total, page, limit} }`.
5. **Secretos solo por entorno**, validados al arranque. Nunca en código ni en cliente.

Umbrales: cobertura **≥80%** · funciones **<50 líneas** · archivos **<800** · anidamiento
**<4** · JS por página **<300 kB** gzip.

## Comandos

| Acción | Comando |
|---|---|
| Levantar el entorno | `docker compose up` |
| Tests backend | `docker compose exec api pytest` |
| Tests frontend | `exec web bun test` · solo integración: `bun test tests/integration` |
| E2E | `docker compose --profile e2e run --rm e2e` |
| Cobertura | `exec api pytest --cov` · `exec web bun test --coverage` |
| Migraciones | `docker compose exec api alembic upgrade head` |
| Lint / typecheck | `exec api ruff check .` · `exec web bun run typecheck` |

## Módulos de referencia

Leer **solo el que aplique**. No están precargados: son rutas normales, se abren con `Read`.

| Módulo | Leer cuando |
|---|---|
| `.claude/docs/backend.md` | Se toca `apps/api`: routers, servicios, DI, schemas |
| `.claude/docs/frontend.md` | Se toca `apps/web`: componentes, RSC, estado, formularios |
| `.claude/docs/dataviz.md` | Se crea o edita un gráfico, KPI o dashboard |
| `.claude/docs/rag.md` | Se toca ingesta, chunking, embeddings, retrieval o evals |
| `.claude/docs/data.md` | Se escribe SQL, un modelo o una migración |
| `.claude/docs/chat-ui.md` | Se toca la interfaz de chat o el streaming |
| `.claude/docs/containers.md` | Se toca un Dockerfile, el compose o la config de entornos |
| `.claude/docs/quality.md` | Antes de un commit, PR o release |
| `.claude/docs/toolkit.md` | Duda sobre qué agente o skill usar para una tarea |
| `docs/epics/README.md` | Se planifica, se retoma o se cierra una historia de usuario |

> **Mantener estas rutas planas.** Prefijarlas con arroba las vuelve imports *eager*: el
> archivo entero se inyecta en cada sesión y se anula el propósito de esta estructura.

## Agentes

Feature o bugfix → `tdd-guide` (tests primero). Tras escribir código → `code-reviewer`. Antes
de commit con auth, datos de tenant o pagos → `security-reviewer`.
Mapa completo de tarea → agente/skill en `.claude/docs/toolkit.md`.

Flujo: tests primero (RED → GREEN → refactor) → revisión → commit convencional. Detalle del
checklist previo a commit en `.claude/docs/quality.md`.
