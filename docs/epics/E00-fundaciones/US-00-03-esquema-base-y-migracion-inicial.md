# US-00-03 · Esquema base multi-tenant y migración inicial

**Epic** E00 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-00-01, US-00-02 · **Bloquea a** US-00-05, US-01-01, US-01-05

## Historia

Como **desarrollador**, quiero **un esquema inicial con tenancy y migraciones reversibles**,
para **que toda tabla que se añada después herede el mismo patrón de aislamiento en vez de
improvisarlo**.

## Contexto

`.claude/docs/data.md` fija el modelo: base compartida con `tenant_id` en toda tabla de
negocio, índices que empiezan por él, claves únicas compuestas y RLS como segunda barrera.
Esta historia lo materializa en las dos primeras tablas y en el andamiaje de Alembic, para
que las migraciones de E03 y E04 solo tengan que seguir el patrón.

La tabla de chunks con la columna `vector(N)` **no** se crea aquí: su dimensión depende del
modelo de embeddings, que todavía no está elegido. Se difiere a US-04-04.

## Criterios de aceptación

- **CA-1** · Dado un contenedor `db` recién creado, cuando ejecuto
  `docker compose exec api alembic upgrade head`, entonces se crean `tenants` y `users` y la
  extensión `vector` queda habilitada.
- **CA-2** · Dado el esquema aplicado, cuando ejecuto `alembic downgrade base`, entonces la
  base vuelve a su estado inicial sin errores.
- **CA-3** · Dada la tabla `users`, cuando inspecciono su definición, entonces `tenant_id` es
  `NOT NULL` con clave foránea a `tenants`.
- **CA-4** · Dada una restricción de unicidad sobre datos de negocio, cuando la inspecciono,
  entonces es compuesta con `tenant_id` — nunca global.
- **CA-5** · Dado un índice pensado para consultas frecuentes, cuando miro sus columnas,
  entonces la primera es `tenant_id`.
- **CA-6** · Dado que RLS está activo en las tablas de negocio, cuando una sesión sin tenant
  fijado consulta la tabla, entonces no obtiene filas.
- **CA-7** · Dado el comando de semillas de desarrollo, cuando lo ejecuto, entonces existen al
  menos dos tenants con datos propios, para que una fuga se note durante el desarrollo.
- **CA-8** · Dado el repositorio base, cuando un método intenta consultar sin `tenant_id`,
  entonces no compila o falla en test: `tenant_id` no es un parámetro opcional.

## Alcance

**Incluye** · Configuración de Alembic, migración inicial (extensión `vector`, `tenants`,
`users`, índices, RLS), modelos SQLAlchemy async correspondientes, clase base de repositorio
con el filtro de tenant aplicado en un solo sitio, script de semillas con dos tenants.

**No incluye** · `documents` (US-03-03), `document_chunks` con la columna vectorial (US-04-04),
`conversations` y `messages` (US-05-05), tablas de agregados de uso (US-06-02). Cada una llega
con su propia migración.

## Notas técnicas

- `apps/api/src/models/` para SQLAlchemy async, `apps/api/src/repositories/base.py` para la
  clase base. El filtro por tenant se aplica ahí, no repetido en cada método — un método de
  repositorio que acepta `tenant_id` opcional es un bug esperando (`.claude/docs/data.md`).
- `tenants`: `id`, `nombre`, `plan` (`free` | `premium`), `creado_en`. El plan vive aquí para
  que US-01-06 y US-01-07 lo lean sin tabla adicional.
- `users`: `id`, `tenant_id` FK, `email`, `password_hash` nullable (los usuarios de OAuth no
  tienen), `proveedor_auth`, `creado_en`, `ultimo_acceso_en`. `UNIQUE (tenant_id, email)`.
- Una migración por cambio lógico, con `downgrade` que funcione. Revisar siempre el SQL
  autogenerado: Alembic no detecta bien renombrados ni cambios de tipo.
- Índices en tablas grandes con `CREATE INDEX CONCURRENTLY` — regla que aplicará sobre todo en
  E04, pero el patrón se establece aquí.
- RLS activado como segunda barrera. La primera sigue siendo el filtro explícito en la query:
  RLS no exime de escribir `WHERE tenant_id = …`.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/test_migrations.py` | `upgrade head` y `downgrade base` sobre la base real, con semillas cargadas |
| Integración | `apps/api/tests/integration/test_schema.py` | `tenant_id NOT NULL` con FK; unicidad compuesta; primera columna del índice |
| Integración | `apps/api/tests/integration/test_rls.py` | Sesión sin tenant fijado no devuelve filas |
| Fuga entre tenants | `apps/api/tests/integration/test_repositorio_base.py` | El repositorio base con tenant A nunca devuelve filas de B |
| Unitario | `apps/api/tests/unit/repositories/test_base.py` | El repositorio base no expone forma de consultar sin `tenant_id` |

## Definición de hecho

- [x] Tests escritos primero (RED) y ahora en verde
- [x] Cobertura ≥80% en lo tocado
- [x] `upgrade` y `downgrade` probados sobre datos de semilla, no sobre base vacía
- [x] SQL autogenerado por Alembic revisado a mano
- [x] Toda query lleva `tenant_id`; toda consulta de colección lleva `LIMIT`
- [x] `code-reviewer` y `database-reviewer` ejecutados
- [x] `security-reviewer` ejecutado — la historia define el aislamiento entre tenants
