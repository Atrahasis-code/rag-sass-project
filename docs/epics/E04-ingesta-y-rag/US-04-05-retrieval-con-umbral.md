# US-04-05 · Retrieval filtrado por tenant con umbral

**Epic** E04 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-04-04 · **Bloquea a** US-04-06, US-05-02

## Historia

Como **usuario**, quiero **que una pregunta recupere solo fragmentos de mis propios documentos,
y solo si de verdad son relevantes**, para **recibir respuestas fundadas y nunca datos de otra
cuenta**.

## Contexto

Aquí convergen dos de los cinco invariantes de `CLAUDE.md`. El primero, aislamiento por tenant:
`.claude/docs/rag.md` exige que el filtro por `tenant_id` vaya **en la query SQL**, junto al
operador de distancia, nunca como filtrado posterior en Python — porque filtrar después
significa que embeddings de otro tenant ya entraron en el proceso, y basta un bug de orden para
que acaben en el prompt.

El tercero, sin resultados no se inventa: por debajo del umbral se devuelve vacío, y quien
consume decide qué decir. Los valores —`top_k` 20, `top_n` 5, umbral 0.7— están fijados en ese
mismo módulo.

## Criterios de aceptación

- **CA-1** · Dada una consulta, cuando se ejecuta el retrieval, entonces el filtro por
  `tenant_id` está en el `WHERE` de la misma query que calcula la distancia.
- **CA-2** · Dado un corpus con documentos de dos tenants, cuando el tenant A consulta, entonces
  no recupera ningún chunk del tenant B, ni siquiera con puntuación alta.
- **CA-3** · Dada una consulta cuyos mejores resultados quedan por debajo del umbral fijado en
  `.claude/docs/rag.md`, cuando se ejecuta, entonces se devuelve una lista vacía.
- **CA-4** · Dada una consulta con resultados relevantes, cuando se ejecuta, entonces se
  recuperan como máximo los `top_k` fijados y se entregan los `top_n` fijados.
- **CA-5** · Dado cada resultado, cuando se inspecciona, entonces incluye contenido, `source_id`,
  título, posición y puntuación de similitud.
- **CA-6** · Dado el plan de ejecución de la consulta, cuando se analiza, entonces usa el índice
  compuesto que empieza por `tenant_id` y no recorre la tabla entera.
- **CA-7** · Dada una consulta repetida, cuando se ejecuta de nuevo, entonces su embedding se
  reutiliza de caché en lugar de recalcularse.
- **CA-8** · Dado un tenant sin ningún documento indexado, cuando consulta, entonces recibe una
  lista vacía, no un error.
- **CA-9** · Dada una consulta vacía o solo con espacios, cuando llega, entonces se rechaza
  antes de llamar al proveedor de embeddings.
- **CA-10** · Dada la consulta SQL, cuando se construye, entonces está parametrizada: cero
  concatenación de cadenas con entrada de usuario.

## Alcance

**Incluye** · Servicio de retrieval, embedding de la consulta con caché, consulta vectorial con
filtro de tenant y `LIMIT`, aplicación del umbral, forma del resultado con metadatos de cita,
índice compuesto, verificación del plan de ejecución.

**No incluye** · Reranking (ver alcance del `EPIC.md`). La generación de la respuesta
(US-05-02). Búsqueda híbrida. Filtros por documento o por fecha.

## Notas técnicas

- La consulta base está en `.claude/docs/rag.md` y se sigue tal cual:

  ```sql
  SELECT chunk_id, content, 1 - (embedding <=> :q) AS score
  FROM document_chunks
  WHERE tenant_id = :tenant_id          -- primero, siempre
  ORDER BY embedding <=> :q
  LIMIT :top_k;
  ```

- Índice compuesto que empiece por `tenant_id`, o el planner escanea de más (CA-6). Verificar
  con `EXPLAIN ANALYZE` sobre datos realistas, no sobre una tabla de diez filas
  (`.claude/docs/data.md`).
- El umbral se aplica **después** de recuperar los `top_k` y antes de entregar los `top_n`. Un
  resultado por debajo del umbral no se entrega aunque sea el mejor disponible: ese es
  exactamente el caso que el invariante 3 protege.
- Caché de embeddings de consulta en Redis (`.claude/docs/rag.md`): en un producto de analítica
  las mismas preguntas se repiten mucho.
- El servicio devuelve una estructura tipada, no filas crudas: E05 depende de que `source_id`,
  título y posición estén siempre presentes.
- CA-9 evita gastar una llamada al proveedor para una consulta que no puede dar nada.
- El servicio no decide qué responder cuando no hay resultados: devuelve vacío. La redacción de
  "no encontrado en tus datos" es de US-05-02.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Fuga entre tenants | `apps/api/tests/integration/test_retrieval.py` | `test_tenant_a_no_recupera_chunks_de_tenant_b` — con corpus de ambos y consulta que puntúa alto en el ajeno |
| Integración | `apps/api/tests/integration/test_retrieval.py` | `test_devuelve_vacio_cuando_ningun_chunk_supera_el_umbral` |
| Integración | `apps/api/tests/integration/test_retrieval.py` | Se recuperan `top_k` y se entregan `top_n`, según `.claude/docs/rag.md` |
| Integración | `apps/api/tests/integration/test_retrieval.py` | Cada resultado trae `source_id`, título, posición y puntuación |
| Integración | `apps/api/tests/integration/test_retrieval.py` | `EXPLAIN ANALYZE` confirma uso del índice, sin recorrido completo |
| Integración | `apps/api/tests/integration/test_retrieval.py` | Tenant sin documentos → lista vacía, no error |
| Unitario | `apps/api/tests/unit/services/test_retrieval.py` | Consulta vacía se rechaza sin llamar al proveedor |
| Unitario | `apps/api/tests/unit/services/test_retrieval.py` | Consulta repetida reutiliza el embedding cacheado |

Los dos primeros son de los que `.claude/docs/quality.md` marca como no omitibles.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] El filtro de tenant está en el SQL, nunca en Python después de recuperar
- [ ] Test de fuga vectorial en verde
- [ ] Test de umbral no superado en verde
- [ ] `EXPLAIN ANALYZE` revisado sobre datos realistas
- [ ] Consultas parametrizadas, con `LIMIT`
- [ ] `code-reviewer`, `database-reviewer` y `mle-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia decide qué datos llegan al prompt
