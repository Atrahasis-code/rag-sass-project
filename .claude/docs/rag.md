# RAG — ingesta, retrieval y evaluación

Aplica a ingesta, chunking, embeddings, retrieval y el pipeline del asistente.

## Parámetros fijados

Estos valores son decisiones del proyecto, no defaults a improvisar por archivo. Al cambiar
uno hay que **reindexar**: registrarlo aquí y en una ADR.

| Parámetro | Valor | Nota |
|---|---|---|
| Modelo de embeddings | _a fijar en scaffolding_ | La dimensión debe coincidir con la columna `vector(N)` |
| Tamaño de chunk | ~512 tokens | Solapamiento ~15% |
| Índice | `pgvector` HNSW, distancia coseno | IVFFlat solo si el corpus crece mucho |
| `top_k` recuperado | 20 | Antes de reranking |
| `top_n` al LLM | 5 | Tras reranking |
| Umbral de similitud | 0.7 | Por debajo → "no encontrado", no se inventa |

## Aislamiento por tenant en el retrieval

El filtro por `tenant_id` va **en la query SQL**, junto al operador de distancia — nunca como
filtrado posterior en Python. Filtrar después de recuperar significa que embeddings de otro
tenant ya entraron en el proceso, y basta un bug de orden para que acaben en el prompt.

```sql
SELECT chunk_id, content, 1 - (embedding <=> :q) AS score
FROM document_chunks
WHERE tenant_id = :tenant_id          -- primero, siempre
ORDER BY embedding <=> :q
LIMIT :top_k;
```

Índice compuesto que empiece por `tenant_id`, o el planner escanea de más.

## Ingesta

- Idempotente: reprocesar el mismo documento no debe duplicar chunks. Clave por hash del
  contenido.
- Chunking respetando límites semánticos (encabezado, párrafo, fila de tabla) antes que corte
  ciego por longitud.
- Metadatos por chunk: `source_id`, `tenant_id`, título, posición, hash. Son lo que permite
  citar después.
- Ingesta en background con estado consultable. Nunca bloqueando una petición HTTP.
- Reintentos con backoff en el proveedor de embeddings; fallo parcial no debe abortar el lote.

## Generación

- El prompt del sistema fija: responder **solo** desde el contexto recuperado, citar cada
  afirmación, y decir explícitamente cuándo no hay información suficiente.
- Contexto insuficiente → se responde que no se encontró. Nunca se rellena con conocimiento
  paramétrico del modelo. Es el fallo que destruye la confianza en un producto de analítica.
- Cada respuesta devuelve las citas con `source_id` para que la UI las enlace.
- Timeout y presupuesto de tokens explícitos por petición.

## Evaluación

Un cambio en chunking, modelo de embeddings, `top_k` o prompt **no se mergea sin evals**.

- Conjunto dorado de preguntas con los chunks correctos esperados.
- Métricas de retrieval: recall@k y MRR.
- Métricas de generación: fidelidad al contexto y presencia de citas válidas.
- Registrar por versión para detectar regresiones.

## Coste y latencia

- Cachear embeddings de consultas repetidas.
- El reranking cuesta: medir si mejora recall lo suficiente para justificarlo.
- Registrar tokens por petición y por tenant — es entrada directa a la facturación.
- El chat va por streaming: el primer token debe salir rápido aunque la respuesta sea larga.

Skills: `iterative-retrieval`, `eval-harness`, `cost-aware-llm-pipeline`, `mle-workflow`.
