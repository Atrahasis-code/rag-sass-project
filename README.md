# analytics-saas-rag-platform

SaaS de analítica multi-tenant con asistente de IA (RAG) e interfaz de chat.

Todo corre en contenedores. **La máquina anfitriona solo necesita Docker**: ni Python, ni Bun,
ni Postgres, ni Redis instalados.

## Arranque desde un clon limpio

```bash
git clone <repo> analytics-saas-rag-platform
cd analytics-saas-rag-platform
cp .env.example .env          # único paso manual
docker compose up             # la primera vez construye las imágenes: tarda
```

Cuando los cuatro servicios estén saludables:

| Qué | Dónde |
|---|---|
| Web (Next.js) | <http://localhost:3000> |
| API (FastAPI) | <http://localhost:8000> |
| Documentación OpenAPI | <http://localhost:8000/docs> |
| Salud de la API | <http://localhost:8000/health> |

Comprobación rápida del estado de la plataforma:

```bash
docker compose ps            # los cuatro servicios en (healthy)
curl -s http://localhost:8000/health
```

```json
{
  "success": true,
  "data": { "status": "ok", "checks": { "database": "ok", "redis": "ok" } },
  "error": null,
  "meta": null
}
```

`status` pasa a `degraded` —con `200`, no con error— cuando Postgres o Redis no responden.
Un `/health` que se cae junto a su dependencia no sirve para diagnosticar nada.

## Comandos

| Acción | Comando |
|---|---|
| Levantar el entorno | `docker compose up` |
| Pararlo conservando los datos | `docker compose down` |
| Reconstruir tras cambiar dependencias | `docker compose up --build` |
| Tests backend | `docker compose exec api pytest` · en paralelo: `pytest -n auto` |
| Tests frontend | `docker compose exec web bun test` · solo integración: `bun test tests/integration` |
| E2E | `docker compose --profile e2e run --rm e2e` |
| Cobertura | `docker compose exec api pytest --cov` · `docker compose exec web bun test --coverage` |
| Migraciones | `docker compose exec api alembic upgrade head` |
| Deshacer la última migración | `docker compose exec api alembic downgrade -1` |
| Semillas de desarrollo | `docker compose exec api python -m src.seeds` |
| Lint / typecheck | `docker compose exec api ruff check .` · `docker compose exec web bun run typecheck` |

Los comandos van todos con `docker compose exec` a propósito: un comando que solo funciona
fuera del contenedor no existe.

## Tests

Dos runners, uno por lenguaje —**pytest** para Python, **`bun test`** para todo TypeScript— y
Playwright para E2E, porque Bun no controla un navegador. Todo corre dentro de los
contenedores, contra el Postgres real del compose: nunca contra SQLite.

| Qué | Dónde |
|---|---|
| Backend, unitario e integración | `apps/api/tests/`, espejando `src/` |
| Fuga entre tenants | `apps/api/tests/integration/`, con la fixture `dos_tenants` |
| Componentes React | junto al componente, `*.test.tsx` |
| Frontend ↔ API | `apps/web/tests/integration/`, contra `http://api:8000` real |
| Flujos de usuario | `e2e/` |

**El umbral de cobertura del 80% es una puerta, no un informe:** por debajo, el comando falla.
En backend lo fija `[tool.coverage.report] fail_under` de `apps/api/pyproject.toml`; en
frontend, `coverageThreshold` de `apps/web/bunfig.toml`.

Los tests de base de datos trabajan sobre una base aparte (`analytics_test`), nunca sobre la de
desarrollo, y cada test se aísla en una transacción que se deshace al terminar. Al paralelizar
con `pytest -n auto`, cada worker usa la suya (`analytics_test_gw0`, `gw1`…): compartirla no
sería lento, sería incorrecto — el rollback de un worker cierra la transacción bajo los pies de
otro.

El preload de `bun test` (`apps/web/tests/setup.ts`) registra el DOM y neutraliza lo que
Next.js da por hecho fuera del navegador: `useRouter`, `useSearchParams`, `next/font`,
`next/image` y las importaciones de CSS y SVG. Es fricción de Next.js, no de Bun.

Los Server Components asíncronos no se testean bien en ningún runner: van por E2E.

## Configuración

Todas las variables viven en `.env`, nunca en el código. La API **valida la configuración al
arrancar**: si falta una variable requerida o su valor no vale, el proceso muere con código 1 y
un mensaje que nombra la variable —nunca su valor:

```
Configuración inválida. Revisa las variables de entorno:
  · DATABASE_URL: Field required
  · JWT_SECRET: Value error, debe tener al menos 32 caracteres
Referencia de variables: .env.example
```

Es deliberado que caiga en el arranque en vez de servir peticiones hasta que alguien toque la
ruta que usaba esa variable.

El esquema está en `apps/api/src/core/config.py` y un test comprueba que `.env.example` no
diverge de él. Requeridas: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`. El resto tiene valor por
defecto documentado en `.env.example`.

Con `ENVIRONMENT=production` la API además **rechaza el `JWT_SECRET` de ejemplo**: está en el
historial público del repositorio, así que no es un secreto. Genera uno propio:

```bash
docker run --rm python:3.12-slim python -c "import secrets;print(secrets.token_urlsafe(48))"
```

`DATABASE_URL` y `REDIS_URL` son `SecretStr` porque llevan la contraseña dentro: ningún camino
de serialización (`repr`, `model_dump`, `model_dump_json`, `dict()`, iterar el modelo) las
expone. Para diagnosticar están `settings.database_url_redactada` y `redis_url_redactada`, que
conservan host, puerto y base.

En el frontend, **solo las variables `NEXT_PUBLIC_*` llegan al navegador**. La configuración de
servidor vive en `apps/web/src/lib/env.server.ts`, marcada con `import "server-only"` para que
el build falle si un componente cliente la importa; un test recorre `src/` y bloquea cualquier
lectura de una variable privada fuera de esos módulos.

Los secretos se redactan en los logs (`apps/api/src/core/logging.py`): credenciales en URLs,
cabeceras `Authorization`, cookies y asignaciones tipo `token=…`. Es una red de seguridad, no
un permiso para loguearlos.

## Contrato de la API

Toda respuesta tiene la misma forma, con éxito o con error — es el invariante 4:

```jsonc
// 200
{ "success": true, "data": { … }, "error": null, "meta": null }

// 200 de una colección: `meta` siempre con los tres campos
{ "success": true, "data": [ … ], "error": null,
  "meta": { "total": 128, "page": 2, "limit": 50 } }

// cualquier error
{ "success": false, "data": null, "meta": null,
  "error": { "code": "no_encontrado", "message": "…",
             "correlation_id": "9f0c…", "fields": null } }
```

Se define una vez en `apps/api/src/schemas/common.py` (`ApiResponse[T]`, `respuesta()`,
`respuesta_paginada()`) y ningún endpoint lo compone a mano. Los errores los traduce
`apps/api/src/core/manejadores.py`; **ningún router captura excepciones de dominio**: las lanza
(`apps/api/src/core/errors.py`) y el manejador central les pone el código HTTP.

| Excepción | Código | `error.code` |
|---|---|---|
| `NotFoundError` | 404 | `no_encontrado` |
| `PermissionDeniedError` | 403 | `acceso_denegado` |
| `ValidationError` | 422 | `entrada_invalida` |
| `QuotaExceededError` | 429 | `cuota_superada` |
| `UpstreamError` | 502 | `servicio_externo` |

Un recurso de otro tenant devuelve **404**, no 403: un 403 confirmaría que ese identificador
existe, y eso ya es información ajena.

Lo que falla sin estar previsto sale como `500` genérico. El detalle técnico —consulta, tabla,
cadena de conexión— se queda en el log del servidor. Para cruzar una cosa con la otra, cada
petición lleva un identificador de correlación en la cabecera `X-Request-ID`, en el cuerpo del
error y en cada línea de log de esa petición:

```bash
docker compose logs api | grep 9f0c8a1e   # todo lo que ocurrió en esa petición
```

Lo genera el servidor y se ignora el que mande el cliente: un salto de línea en esa cabecera
sería una entrada de log falsificada.

## Base de datos

**Dos roles, y no por ceremonia.** Row Level Security **no se aplica a un superusuario**, así
que si la API se conectara con el rol que crea la imagen de Postgres, las políticas de
aislamiento no protegerían nada:

| Rol | Quién lo usa | Para qué |
|---|---|---|
| `POSTGRES_USER` (`analytics`) | Alembic y el arnés de tests | Crear la base, la extensión `vector` y el rol de abajo |
| `APP_DB_USER` (`analytics_app`) | La API | Leer y escribir datos, **sujeto a RLS** |

El rol de aplicación lo crea el script de inicialización de `db` en un volumen nuevo, y la
primera migración lo vuelve a crear si falta — así `alembic upgrade head` también funciona
sobre una base que ya existía.

### Aislamiento por tenant

Tres barreras, de dentro afuera:

1. `tenant_id NOT NULL` con FK, unicidad **compuesta** (`UNIQUE (tenant_id, email)`) e índices
   que empiezan por `tenant_id`.
2. El repositorio base (`apps/api/src/repositories/base.py`) añade el `WHERE tenant_id = …` en
   un solo sitio, y no expone ninguna forma de consultar sin tenant.
3. RLS en Postgres: cada tabla de negocio tiene una política que compara con
   `app.tenant_id`, que fija el propio repositorio. **Sin tenant fijado no se ve ninguna fila.**

Compruébalo con las semillas cargadas:

```bash
docker compose exec api python -m src.seeds
docker compose exec db psql -U analytics_app -d analytics \
  -c "SELECT count(*) FROM users;"        # 0: sin tenant fijado no hay filas
```

Las semillas traen **dos** tenants a propósito: con uno solo, una fuga entre tenants no se ve
en desarrollo — se ve en producción.

### Migraciones

Una migración por cambio lógico, con `downgrade` que funcione de verdad. Antes de dar por buena
una migración escrita a mano:

```bash
docker compose exec api alembic check     # ¿modelos y base dicen lo mismo?
```

Las migraciones **no** corren al arrancar `api`: son un paso explícito. Dos réplicas arrancando
a la vez serían dos Alembic compitiendo por la misma base.

## Datos

Postgres y Redis persisten en volúmenes nombrados (`db_data`, `redis_data`).

- `docker compose down` **conserva** los datos.
- `docker compose down -v` **los borra**, sin confirmación y sin vuelta atrás.

## Recarga en caliente

En desarrollo, `apps/api` y `apps/web` se montan desde el host: al guardar un archivo, Uvicorn
y Next.js recargan sin reconstruir la imagen.

Si editas un archivo y el servidor no se entera —pasa en algunos montajes donde inotify no
propaga eventos—, pon `WATCHFILES_FORCE_POLLING=true` (API) o `WATCHPACK_POLLING=true` (web)
en tu `.env` y reinicia. Cuesta CPU; por eso no viene activado.

## Dependencias del frontend

`node_modules` vive en un volumen nombrado, nunca montado desde el host: mezclar binarios
compilados del anfitrión con los del contenedor rompe de formas difíciles de diagnosticar.

El volumen se siembra desde la imagen la primera vez, así que tras tocar `package.json` hay que
reconstruir **y** recrear el volumen:

```bash
docker compose down
docker volume rm analytics-saas-rag_web_node_modules
docker compose up --build
```

El lockfile (`bun.lock`) se commitea y el build usa `--frozen-lockfile`. Para regenerarlo tras
cambiar dependencias, sin instalar Bun en el host ni ensuciar el directorio con `node_modules`:

```bash
docker run --rm -v "$PWD/apps/web":/w -w /tmp oven/bun:1-alpine \
  sh -c 'cp /w/package.json . && bun install --ignore-scripts >/dev/null && cp bun.lock /w/bun.lock'
```

## Estructura

```
apps/api/       FastAPI · src/ y tests/ (unit/ e integration/, espejo de src/)
apps/web/       Next.js · tests junto al componente, integración en tests/integration/
packages/       Código compartido
e2e/            Playwright · flujos críticos que cruzan servicios
infra/          Dockerfiles y configuración de entornos
docs/epics/     Epics e historias de usuario
```

## Servicios

| Servicio | Imagen | Notas |
|---|---|---|
| `api` | `python:3.12-slim` | Uvicorn con `--reload` solo en dev |
| `web` | `oven/bun:1-alpine` | Next.js en dev; build standalone en producción |
| `db` | `pgvector/pgvector:pg16` | Postgres con la extensión `pgvector` ya compilada |
| `redis` | `redis:7-alpine` | Caché y cola de ingesta |
| `e2e` | `mcr.microsoft.com/playwright` | Perfil `e2e`: no se levanta con `up` |

## Problemas frecuentes

| Síntoma | Causa probable |
|---|---|
| `falta en .env — copia .env.example` | No copiaste `.env.example` a `.env` |
| `bind: address already in use` | El puerto ya está ocupado: cambia `API_PORT` / `WEB_PORT` en `.env` |
| `api` reinicia en bucle al arrancar | Mira `docker compose logs api`; suele ser `db` aún sin aceptar conexiones |
| Cambias `package.json` y no se ve el efecto | El volumen `web_node_modules` conserva lo viejo: recrearlo (arriba) |

## Convenciones

Guía del proyecto en [`CLAUDE.md`](CLAUDE.md). Backlog en [`docs/epics/`](docs/epics/README.md).
Una rama por historia (`<tipo>/US-NN-MM-<slug>`) y tests antes que implementación.
