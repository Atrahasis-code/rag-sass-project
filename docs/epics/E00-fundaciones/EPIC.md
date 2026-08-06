# E00 · Fundaciones

**Estado** Pendiente · **Historias** 5 · **Depende de** —

## Objetivo

Que un desarrollador pueda clonar el repositorio, ejecutar `docker compose up` y tener API,
web, Postgres con `pgvector` y Redis funcionando, con el esquema multi-tenant migrado, el
contrato de respuesta HTTP definido y los tres runners de test en verde.

## Requisitos de usuario cubiertos

Ninguno de forma directa: este epic no entrega pantalla. Es la condición previa para que las
historias de producto no tengan que inventarse el esquema, el contrato de respuesta y el
entorno de ejecución cada una por su cuenta.

Se justifica porque el repositorio hoy contiene solo documentación. La alternativa —empezar
por US-01-01— obliga a decidir tenancy, migraciones, formato de error y arnés de tests dentro
de un commit de registro de usuarios, donde nadie los vuelve a encontrar.

## Alcance

**Incluye**

- `compose.yaml` con los cinco servicios y sus healthchecks
- Dockerfiles multi-stage para `api` y `web`
- Configuración por entorno validada al arranque
- Tablas `tenants` y `users` con la primera migración de Alembic
- Sobre de respuesta uniforme y traducción central de excepciones
- Arnés de pytest, `bun test` y Playwright con umbral de cobertura

**No incluye**

- Lógica de autenticación — E01
- Componentes visuales y tema — E02
- Tablas de documentos, chunks y vectores — se crean en E03 y E04, cada una con su migración
- Pipeline de CI en un proveedor concreto: el arnés debe correr con `docker compose`, y eso
  es lo que un CI ejecutaría

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-00-01](US-00-01-entorno-reproducible.md) | Entorno reproducible con Docker Compose | Must | L | — |
| [US-00-02](US-00-02-configuracion-y-secretos.md) | Configuración y secretos validados al arranque | Must | M | US-00-01 |
| [US-00-03](US-00-03-esquema-base-y-migracion-inicial.md) | Esquema base multi-tenant y migración inicial | Must | M | US-00-01, US-00-02 |
| [US-00-04](US-00-04-sobre-de-respuesta-y-errores.md) | Sobre de respuesta uniforme y manejo central de errores | Must | M | US-00-01 |
| [US-00-05](US-00-05-arnes-de-tests.md) | Arnés de tests y cobertura | Must | L | US-00-01, US-00-03 |

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | US-00-03 crea `tenant_id NOT NULL` con FK e índices que empiezan por él; las semillas traen dos tenants para que una fuga se note en desarrollo |
| 4 · Sobre de respuesta uniforme | US-00-04 lo implementa una vez en `create_app()`; ninguna historia posterior lo redefine |
| 5 · Secretos solo por entorno | US-00-02 falla el arranque si falta una variable requerida, y las imágenes no llevan secretos horneados |

Los invariantes 2 y 3 (citas y "sin resultados no se inventa") pertenecen a E04 y E05.

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El modelo de embeddings no está decidido y fija la dimensión de `vector(N)` | Cambiarlo después obliga a reindexar todo | US-00-03 **no** crea la tabla de vectores. Se difiere a US-04-04, cuando el modelo ya esté elegido y documentado como ADR |
| `pgvector/pgvector` va por detrás de los tags de `postgres` oficial | Bloquea subir de major | Asumido y documentado en `.claude/docs/containers.md`. No se sube de major sin imagen publicada |
| Montar `node_modules` o `.venv` desde el host | Fallos opacos por binarios mezclados | Volúmenes nombrados, verificado en US-00-01 |

## Módulos de referencia

- `.claude/docs/containers.md` — servicios, multi-stage, healthchecks, tests en contenedor
- `.claude/docs/data.md` — tenancy, índices, reglas de migración
- `.claude/docs/backend.md` — `create_app()`, dependencias, errores, schemas
- `.claude/docs/quality.md` — dónde va cada tipo de test y el umbral de cobertura

## Definición de terminado del epic

- [ ] `docker compose up` desde un clon limpio deja los cuatro servicios de dev sanos
- [ ] `docker compose exec api pytest` y `docker compose exec web bun test` en verde
- [ ] `docker compose exec api alembic upgrade head` y `downgrade base` funcionan sobre la
      base con semillas
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` ejecutado sobre el conjunto
- [ ] `security-reviewer` sobre la gestión de configuración y secretos
