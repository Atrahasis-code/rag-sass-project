# Datos — PostgreSQL, multi-tenancy y migraciones

## Modelo de tenancy

Base de datos compartida con `tenant_id` en toda tabla de negocio. Reglas:

- `tenant_id NOT NULL` con FK a `tenants`.
- Todo índice de consulta frecuente **empieza** por `tenant_id`.
- Toda clave única es compuesta con `tenant_id` (`UNIQUE (tenant_id, slug)`), nunca global.
- Row Level Security en Postgres como segunda barrera, no como única defensa.

El filtro por tenant se aplica en la capa de repositorio, en un sitio, no repetido a mano en
cada método. Un método de repositorio que acepta `tenant_id` opcional es un bug esperando.

## Consultas

- Siempre parametrizadas. Cero concatenación de strings con datos de usuario.
- `LIMIT` en toda consulta que devuelva colecciones. Sin excepción: en analítica las tablas
  crecen rápido y una consulta sin límite tumba el servicio.
- Paginación por keyset (cursor) para listas grandes; `OFFSET` se degrada con la profundidad.
- Evitar N+1: cargar relaciones explícitamente con join o batch.
- `EXPLAIN ANALYZE` sobre datos realistas antes de dar por buena una consulta de dashboard.

## Vectores

- Columna `vector(N)` con N igual a la dimensión del modelo de embeddings vigente.
- Índice HNSW con distancia coseno.
- Cambiar de modelo de embeddings obliga a reindexar todo: se planifica como migración de
  datos, no como cambio de configuración.

## Migraciones

- Alembic, una migración por cambio lógico, con `downgrade` que funcione.
- Revisar el SQL autogenerado: Alembic no detecta bien renombrados ni cambios de tipo.
- Sin downtime: añadir columna nullable → backfill por lotes → añadir constraint → migrar
  lecturas → eliminar lo viejo. Nunca en un solo paso sobre una tabla grande.
- Índices en tablas grandes con `CREATE INDEX CONCURRENTLY`.
- Probar la migración sobre un volumen de datos parecido a producción antes de aplicarla.

## Series temporales y agregados

Siendo un producto de analítica:

- Particionar por rango de fecha las tablas de eventos.
- Precalcular agregados de dashboards (vistas materializadas o tablas de rollup) en vez de
  agregar en cada carga de página.
- Definir política de retención desde el principio: qué se conserva crudo y por cuánto.

Skills: `postgres-patterns`, `database-migrations`, `clickhouse-io`, `redis-patterns`.
Agente: `database-reviewer`.
