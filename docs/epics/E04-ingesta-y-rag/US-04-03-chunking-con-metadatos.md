# US-04-03 · Chunking semántico con metadatos de cita

**Epic** E04 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-04-02 · **Bloquea a** US-04-04, US-05-04

## Historia

Como **usuario**, quiero **que las respuestas me señalen exactamente de qué parte de qué
documento salieron**, para **poder comprobarlas yo mismo**.

## Contexto

Invariante 2 de `CLAUDE.md`: toda respuesta del asistente devuelve sus fuentes con `source_id`.
Esa promesa se cumple o se rompe **aquí**: si el chunk no lleva sus metadatos, E05 no tiene con
qué citar, y añadirlos después obliga a reindexar todo el corpus.

Los parámetros están fijados en `.claude/docs/rag.md` —~512 tokens por chunk, solapamiento
~15%— y no se improvisan por archivo. Cambiarlos exige reindexar y registrarlo como ADR.

## Criterios de aceptación

- **CA-1** · Dado un texto extraído, cuando se chunkea, entonces cada fragmento ronda el tamaño
  fijado en `.claude/docs/rag.md`, con el solapamiento indicado allí.
- **CA-2** · Dado un texto con encabezados y párrafos, cuando se chunkea, entonces los cortes
  respetan esos límites antes que cortar a ciegas por longitud.
- **CA-3** · Dado un CSV, cuando se chunkea, entonces una fila no se parte por la mitad y cada
  fragmento conserva las cabeceras necesarias para interpretarlo.
- **CA-4** · Dado cualquier chunk generado, cuando lo inspecciono, entonces lleva `source_id`,
  `tenant_id`, título del documento, posición de origen y hash.
- **CA-5** · Dado un párrafo más largo que el tamaño de chunk, cuando se procesa, entonces se
  divide sin perder contenido y los fragmentos resultantes se solapan.
- **CA-6** · Dado el mismo documento procesado dos veces, cuando se compara el resultado,
  entonces los chunks y sus hashes son idénticos: el chunking es determinista.
- **CA-7** · Dado un documento cuyo texto no llega al tamaño de un chunk, cuando se procesa,
  entonces genera un único chunk válido con todos sus metadatos.
- **CA-8** · Dado un chunk, cuando se usa su posición de origen, entonces permite localizar el
  fragmento dentro del documento original para destacarlo en la interfaz.
- **CA-9** · Dado el conjunto de chunks de un documento, cuando se concatenan sin solapamiento,
  entonces cubren todo el contenido extraído: no se pierde texto por el camino.

## Alcance

**Incluye** · Estrategia de chunking con límites semánticos, tratamiento específico del CSV,
solapamiento, metadatos completos por chunk, hash por chunk, determinismo, tabla
`document_chunks` sin la columna vectorial.

**No incluye** · La columna `vector(N)` y su índice HNSW: dependen del modelo de embeddings y
se crean en US-04-04. La generación de embeddings. La interfaz de la cita (US-05-04).

## Notas técnicas

- Tabla `document_chunks` con `id`, `tenant_id` FK, `document_id` FK, `contenido`,
  `source_id`, `titulo`, `posicion`, `hash_chunk`, `orden`. Índice que empieza por `tenant_id`
  (`.claude/docs/data.md`). La columna vectorial se añade en la migración de US-04-04.
- `source_id` es el identificador que viaja hasta la interfaz y que el usuario pulsa para ver
  el origen. Es estable: no cambia al reprocesar un documento idéntico (CA-6).
- La `posicion` guarda lo que US-04-02 conservó —página, línea o fila— más el desplazamiento
  dentro del texto extraído. Es lo que hace posible destacar el fragmento exacto (CA-8).
- CA-6 importa por dos razones: la idempotencia de la ingesta (US-04-01 CA-6) se apoya en el
  hash del chunk, y sin determinismo los evals de US-04-06 no son reproducibles.
- El solapamiento evita que una frase partida entre dos chunks quede irrecuperable para el
  retrieval. Es la razón de que el 15% no sea un número arbitrario.
- Chunking en funciones <50 líneas y anidamiento <4: es el sitio donde más fácil se acumula un
  bucle con cuatro condiciones dentro.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | Tamaño y solapamiento dentro de lo fijado en `.claude/docs/rag.md` |
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | Los cortes respetan encabezados y párrafos |
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | CSV: ninguna fila partida; cabeceras conservadas |
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | Determinismo: dos ejecuciones producen los mismos chunks y hashes |
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | Documento corto → un chunk con metadatos completos |
| Unitario | `apps/api/tests/unit/services/test_chunking.py` | Cobertura total: los chunks contienen todo el texto extraído |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Los chunks persistidos llevan `tenant_id`, `source_id`, título y posición |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Los chunks de un documento solo son legibles por su tenant |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Todo chunk lleva `source_id`, `tenant_id`, título, posición y hash
- [ ] Chunking determinista, verificado por test
- [ ] Sin pérdida de contenido entre extracción y chunks
- [ ] Parámetros tomados de `.claude/docs/rag.md`, no redefinidos aquí
- [ ] `code-reviewer` y `database-reviewer` ejecutados
