# US-04-01 · Cola de ingesta en segundo plano

**Epic** E04 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-03-03 · **Bloquea a** US-04-02, US-04-03, US-04-04

## Historia

Como **usuario**, quiero **seguir usando la aplicación mientras mi documento se procesa**,
para **no quedarme mirando una pantalla bloqueada durante minutos**.

## Contexto

`.claude/docs/rag.md` lo fija: ingesta en background con estado consultable, nunca bloqueando
una petición HTTP. Un PDF de doscientas páginas son cientos de llamadas al proveedor de
embeddings; sostener eso en el ciclo de una petición garantiza timeouts.

Esta historia monta el andamiaje —cola, trabajador, estados, reintentos— que las tres
siguientes rellenan con las etapas reales.

## Criterios de aceptación

- **CA-1** · Dado un documento recién registrado, cuando se encola su ingesta, entonces la
  petición HTTP responde de inmediato, sin esperar al procesamiento.
- **CA-2** · Dado un trabajo encolado, cuando el trabajador lo toma, entonces el estado del
  documento pasa a `procesando` y es consultable por la API.
- **CA-3** · Dado un trabajo que termina bien, cuando finaliza, entonces el documento queda en
  `listo` y su estado lo refleja.
- **CA-4** · Dado un trabajo que falla, cuando se agotan los reintentos, entonces el documento
  queda en `error` con un motivo comprensible para el usuario, sin trazas internas.
- **CA-5** · Dado un fallo transitorio del proveedor externo, cuando ocurre, entonces se
  reintenta con espera creciente antes de darlo por fallido.
- **CA-6** · Dado el mismo documento encolado dos veces, cuando se procesa, entonces no se
  duplican chunks: la ingesta es idempotente por hash de contenido.
- **CA-7** · Dado que el trabajador se reinicia a mitad de un trabajo, cuando vuelve, entonces
  el trabajo se recupera o se marca como fallido, pero no queda en `procesando` para siempre.
- **CA-8** · Dado un documento eliminado mientras se procesaba, cuando el trabajador continúa,
  entonces detecta que ya no existe y aborta sin escribir nada.
- **CA-9** · Dado un trabajo en curso, cuando consulto el estado del documento, entonces la
  consulta está acotada a mi `tenant_id`.
- **CA-10** · Dado un lote de varios documentos, cuando uno falla, entonces los demás siguen
  procesándose.

## Alcance

**Incluye** · Cola sobre Redis, proceso trabajador, máquina de estados del documento,
reintentos con espera creciente, límite de reintentos, recuperación de trabajos huérfanos,
registro estructurado de cada etapa, servicio del trabajador en el compose.

**No incluye** · Las etapas concretas de extracción, chunking y embeddings (US-04-02 a
US-04-04): esta historia las orquesta como pasos vacíos que se rellenan después. Prioridades de
cola por plan. Panel de administración de la cola.

## Notas técnicas

- Cola en Redis, que ya está en el compose como "caché y colas de ingesta"
  (`.claude/docs/containers.md`). No se añade una dependencia nueva para esto.
- El trabajador corre como servicio propio del compose, no como hilo dentro de `api`: así se
  reinicia y se escala por separado, y un procesamiento pesado no compite con las peticiones
  HTTP.
- Máquina de estados: `subiendo` → `procesando` → `listo`, con `error` terminal. El enum lo
  define US-03-03 y aquí se implementan las transiciones. Ninguna transición salta pasos.
- CA-7 se resuelve con visibilidad limitada del mensaje: si el trabajador no confirma en un
  plazo, el trabajo vuelve a la cola. Sin eso, un reinicio deja documentos en `procesando`
  eternamente, que es el estado zombi clásico de una cola.
- CA-6 apoyado en el hash de contenido de US-03-03: reprocesar el mismo documento no duplica
  chunks (`.claude/docs/rag.md`).
- CA-8 es la contraparte de US-03-05 CA-5: cada etapa comprueba que el documento sigue vivo
  antes de escribir.
- Reintentos con espera creciente; fallo parcial de un lote no aborta el lote entero.
- Los mensajes de error guardados en `error_mensaje` son para el usuario: el detalle técnico va
  al log, con el identificador de correlación de US-00-04.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_cola_ingesta.py` | Transiciones de estado válidas; las inválidas se rechazan |
| Unitario | `apps/api/tests/unit/services/test_cola_ingesta.py` | Reintentos con espera creciente y tope; al agotarse, estado `error` |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Encolar responde de inmediato y el documento acaba en `listo` |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Trabajo huérfano tras reinicio se recupera o falla, nunca queda en `procesando` |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Documento borrado a mitad: el trabajador aborta sin escribir |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Mismo documento encolado dos veces no duplica chunks |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El estado de ingesta solo es consultable por su tenant |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Ninguna petición HTTP espera al procesamiento
- [ ] Sin documentos atrapados en `procesando` tras un reinicio
- [ ] Ingesta idempotente verificada por test
- [ ] Mensajes de error sin trazas internas
- [ ] `code-reviewer` ejecutado
