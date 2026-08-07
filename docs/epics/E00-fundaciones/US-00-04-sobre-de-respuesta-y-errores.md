# US-00-04 · Sobre de respuesta uniforme y manejo central de errores

**Epic** E00 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-00-01 · **Bloquea a** todas las historias con endpoint

## Historia

Como **desarrollador del frontend**, quiero **que toda respuesta de la API tenga la misma
forma, incluidos los errores**, para **escribir un cliente que no tenga un caso especial por
endpoint**.

## Criterios de aceptación

- **CA-1** · Dado cualquier endpoint que devuelve datos, cuando responde con éxito, entonces
  el cuerpo es `{ success: true, data: …, error: null, meta: … }`.
- **CA-2** · Dado un endpoint que devuelve una colección, cuando responde, entonces `meta`
  incluye `total`, `page` y `limit`.
- **CA-3** · Dado un error de validación de entrada, cuando la petición se procesa, entonces
  responde `422` con `success: false`, `data: null` y un `error` que indica qué campo falló.
- **CA-4** · Dada una excepción de dominio propia, cuando llega al manejador central, entonces
  se traduce al código HTTP que le corresponde, sin que el router tenga que capturarla.
- **CA-5** · Dada una excepción inesperada, cuando llega al manejador central, entonces el
  cliente recibe `500` con un mensaje genérico y un identificador de correlación, y el detalle
  técnico queda en el log del servidor.
- **CA-6** · Dado un fallo de base de datos o del proveedor de LLM, cuando se traduce a
  respuesta, entonces el cuerpo **no** contiene `str(e)` crudo, nombres de tabla ni credenciales.
- **CA-7** · Dado un endpoint que devuelve datos de aplicación, cuando se define, entonces
  declara `response_model`; sin él no pasa revisión.
- **CA-8** · Dado un modelo de respuesta, cuando lo inspecciono, entonces no expone
  contraseñas, hashes, tokens ni estado interno de autenticación.

## Alcance

**Incluye** · Genérico `ApiResponse[T]` en `apps/api/src/schemas/common.py`, helpers de
construcción para respuesta simple y paginada, jerarquía de excepciones de dominio,
`exception_handler` central registrado en `create_app()`, identificador de correlación por
petición y su presencia en los logs.

**No incluye** · Rate limiting (US-05-07 lo introduce para el chat; cada endpoint caro añade
el suyo). Internacionalización de mensajes de error. Reintentos de cliente.

## Notas técnicas

- El sobre es el invariante 4 de `CLAUDE.md`. Se implementa **una vez** aquí; ninguna historia
  posterior lo redefine ni lo envuelve otra vez.
- Jerarquía prevista en `apps/api/src/core/errors.py`: `DomainError` como base, con
  `NotFoundError` → 404, `PermissionDeniedError` → 403, `ValidationError` → 422,
  `QuotaExceededError` → 429, `UpstreamError` → 502. Las historias posteriores añaden
  subclases, no manejadores nuevos.
- Un tenant que pide un recurso de otro recibe 403 o 404, **nunca** datos
  (`.claude/docs/quality.md`). La decisión entre 403 y 404 se toma aquí y se aplica igual en
  todos los endpoints.
- Paginación por keyset para listas grandes; `meta` la refleja sin filtrar el cursor interno.
- El identificador de correlación viaja en la respuesta de error y en cada línea de log de esa
  petición: es lo que permite cruzar un fallo del cliente con su traza.
- El filtro de redacción de logs de US-00-02 aplica también aquí.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/schemas/test_common.py` | Forma del sobre en éxito, en error y en colección paginada |
| Unitario | `apps/api/tests/unit/core/test_errors.py` | Cada excepción de dominio se traduce a su código HTTP |
| Integración | `apps/api/tests/integration/test_manejo_de_errores.py` | Excepción inesperada → 500 genérico + correlación; el detalle solo en log |
| Integración | `apps/api/tests/integration/test_manejo_de_errores.py` | Error de base de datos no filtra nombres de tabla ni credenciales al cliente |
| Frontend ↔ API | `apps/web/tests/integration/envelope.test.ts` | El cliente recibe la forma esperada en 200, 401, 403, 422 |

## Definición de hecho

- [x] Tests escritos primero (RED) y ahora en verde
- [x] Cobertura ≥80% en lo tocado
- [x] Ningún router captura excepciones de dominio por su cuenta
- [x] Mensajes de error sin esquema interno ni credenciales
- [x] Errores manejados explícitamente, sin `except: pass`
- [x] `code-reviewer` y `fastapi-reviewer` ejecutados
