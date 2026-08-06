# US-04-04 · Embeddings idempotentes con reintentos

**Epic** E04 · **Prioridad** Must · **Talla** L
**Bloqueada por** US-04-03 · **Bloquea a** US-04-05

## Historia

Como **usuario**, quiero **que mis documentos queden indexados de forma fiable aunque el
proveedor externo falle a ratos**, para **no tener que volver a subirlos**.

## Contexto

Esta historia toma la decisión que `.claude/docs/rag.md` deja marcada como pendiente: el
**modelo de embeddings**. Su dimensión fija la columna `vector(N)`, y cambiarlo después obliga
a reindexar todo el corpus como migración de datos, no como cambio de configuración
(`.claude/docs/data.md`). Por eso se elige aquí, con el pipeline ya construido, y se registra
como ADR antes de implementarse.

## Criterios de aceptación

- **CA-1** · Dado el modelo de embeddings elegido, cuando se documenta, entonces existe una ADR
  con la decisión, su dimensión y el criterio para cambiarlo, y la tabla de `.claude/docs/rag.md`
  queda actualizada.
- **CA-2** · Dada la tabla de chunks, cuando se aplica la migración, entonces existe la columna
  `vector(N)` con N igual a la dimensión del modelo, y un índice HNSW con distancia coseno.
- **CA-3** · Dado un lote de chunks, cuando se generan sus embeddings, entonces se envían
  agrupados y no uno por petición.
- **CA-4** · Dado un chunk cuyo hash ya tiene embedding calculado, cuando se procesa de nuevo,
  entonces se reutiliza y no se vuelve a llamar al proveedor.
- **CA-5** · Dado un fallo transitorio del proveedor, cuando ocurre, entonces se reintenta con
  espera creciente antes de darlo por fallido.
- **CA-6** · Dado que falla parte de un lote, cuando ocurre, entonces los chunks correctos se
  guardan y solo se reintentan los fallidos: un fallo parcial no aborta el lote.
- **CA-7** · Dada una llamada al proveedor, cuando se realiza, entonces tiene timeout explícito
  y se ejecuta de forma asíncrona.
- **CA-8** · Dado un error del proveedor, cuando llega al usuario, entonces no expone el mensaje
  crudo, que puede filtrar detalles de la petición o credenciales.
- **CA-9** · Dado el documento con todos sus chunks indexados, cuando termina la etapa, entonces
  pasa a `listo` y sus chunks son recuperables.
- **CA-10** · Dado un chunk indexado, cuando se inspecciona su fila, entonces lleva `tenant_id`
  junto a su vector: el filtro por tenant tiene que poder aplicarse en la misma query.
- **CA-11** · Dado el conjunto de tests, cuando se ejecuta, entonces no llama al proveedor real:
  usa uno simulado con dimensiones consistentes.

## Alcance

**Incluye** · ADR del modelo, migración con la columna vectorial y el índice HNSW, cliente del
proveedor con timeout y reintentos, procesamiento por lotes, caché por hash, tolerancia a fallo
parcial, proveedor simulado para tests.

**No incluye** · El retrieval (US-04-05). Reranking. Cambiar de modelo y reindexar: se
documenta el procedimiento en la ADR, no se implementa.

## Notas técnicas

- La elección del modelo es una decisión de arquitectura y va por ADR **antes** de
  implementarse (`.claude/docs/quality.md`). Criterios a comparar: dimensión frente a coste de
  almacenamiento e indexado, calidad en español, latencia y precio por millón de tokens.
- Índice HNSW con distancia coseno, sobre `pgvector`. IVFFlat solo si el corpus crece mucho
  (`.claude/docs/rag.md`).
- La caché por hash (CA-4) cubre dos casos que se dan mucho: reprocesar un documento tras un
  fallo, y dos usuarios subiendo el mismo fichero. En un proyecto de portafolio también evita
  gastar en el proveedor cada vez que se itera.
- El embedding es I/O: async con timeout explícito (`.claude/docs/backend.md`).
- CA-6 evita el peor comportamiento posible: un lote de 400 chunks que falla en el 399 y
  reintenta los 400 desde cero, pagando otra vez por todos.
- CA-8 conecta con `.claude/docs/backend.md`: nunca devolver el `str(e)` crudo del proveedor.
- El índice se crea con `CREATE INDEX CONCURRENTLY` si la tabla ya tiene volumen.
- La clave del proveedor viene del objeto de configuración validado en US-00-02 y se añade a
  `.env.example`.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_embeddings.py` | Los chunks se envían por lotes, no de uno en uno |
| Unitario | `apps/api/tests/unit/services/test_embeddings.py` | Hash ya calculado → no se llama al proveedor |
| Unitario | `apps/api/tests/unit/services/test_embeddings.py` | Fallo transitorio → reintento con espera creciente |
| Unitario | `apps/api/tests/unit/services/test_embeddings.py` | Fallo parcial del lote → se guardan los buenos, se reintentan los malos |
| Unitario | `apps/api/tests/unit/services/test_embeddings.py` | El error del proveedor no se propaga crudo al usuario |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Documento completo llega a `listo` con todos sus vectores |
| Integración | `apps/api/tests/integration/test_migrations.py` | La migración de la columna vectorial y el índice HNSW sube y baja |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Cada fila vectorial lleva su `tenant_id` correcto |

## Definición de hecho

- [ ] ADR del modelo de embeddings escrita y aprobada antes de implementar
- [ ] `.claude/docs/rag.md` actualizado con el modelo elegido y su dimensión
- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Ningún test llama al proveedor real
- [ ] Timeout explícito en toda llamada al proveedor
- [ ] Errores del proveedor traducidos, nunca crudos
- [ ] `code-reviewer`, `database-reviewer` y `mle-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia maneja claves de API externas
