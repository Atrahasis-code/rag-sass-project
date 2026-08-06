# E04 · Ingesta y RAG

**Estado** Pendiente · **Historias** 6 · **Depende de** E03

## Objetivo

Que el contenido de un documento subido acabe convertido en chunks con sus vectores, y que una
pregunta recupere exactamente los fragmentos relevantes **del tenant que pregunta** — o
ninguno, si nada supera el umbral.

## Requisitos de usuario cubiertos

Ninguno de forma visible: este epic no tiene pantalla. Es lo que hace posibles tres requisitos
del módulo del asistente, que se completan en E05:

- **Consultas contextuales** sin alucinación — el retrieval con umbral de US-04-05 es la mitad
  del mecanismo; la otra mitad es el prompt de US-05-02.
- **Transparencia de fuentes** — los metadatos de cita que genera US-04-03 son lo que permite
  citar después.
- **Estado de procesamiento** — la cola de US-04-01 alimenta el indicador de US-03-04.

## Por qué está separado del chat

El pipeline se puede evaluar solo: recall@k y MRR contra un conjunto dorado, sin que exista
interfaz. Si se mezcla con E05, la calidad del retrieval se acaba depurando a través de una UI
de streaming, que es la peor forma posible de hacerlo — cada iteración cuesta una conversación
completa y el resultado se juzga a ojo.

## Alcance

**Incluye**

- Cola de ingesta en segundo plano con estado consultable
- Extracción de texto de PDF, CSV y TXT
- Chunking semántico con los metadatos que permiten citar
- Embeddings idempotentes, con reintentos y tolerancia a fallo parcial
- Retrieval filtrado por tenant, con umbral de similitud
- Arnés de evaluación con conjunto dorado

**No incluye**

- Generación de la respuesta y su prompt — US-05-02
- Streaming y cualquier superficie de chat — E05
- Reranking: `.claude/docs/rag.md` fija `top_k` 20 antes de reranking y `top_n` 5 después. La
  primera implementación puede pasar los 5 mejores directamente; introducir el reranker es una
  mejora posterior que exige medir si el recall mejora lo suficiente para justificar su coste
- OCR de PDF escaneado
- Búsqueda híbrida léxica + vectorial

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-04-01](US-04-01-cola-de-ingesta.md) | Cola de ingesta en segundo plano | Must | M | US-03-03 |
| [US-04-02](US-04-02-extraccion-de-texto.md) | Extracción de texto por formato | Must | M | US-04-01 |
| [US-04-03](US-04-03-chunking-con-metadatos.md) | Chunking semántico con metadatos de cita | Must | M | US-04-02 |
| [US-04-04](US-04-04-embeddings-idempotentes.md) | Embeddings idempotentes con reintentos | Must | L | US-04-03 |
| [US-04-05](US-04-05-retrieval-con-umbral.md) | Retrieval filtrado por tenant con umbral | Must | M | US-04-04 |
| [US-04-06](US-04-06-arnes-de-evaluacion.md) | Arnés de evaluación del retrieval | Must | M | US-04-05 |

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | US-04-05 pone `tenant_id` en la query SQL junto al operador de distancia, nunca como filtrado posterior en Python. Test de fuga vectorial obligatorio |
| 2 · Citas siempre | US-04-03 genera `source_id`, título, posición y hash por chunk. Sin esos metadatos, E05 no puede citar |
| 3 · Sin resultados no se inventa | US-04-05 devuelve vacío por debajo del umbral 0.7, y el test que lo verifica es de los que `.claude/docs/quality.md` marca como no omitibles |

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El modelo de embeddings sigue sin fijarse y determina `vector(N)` | Cambiarlo obliga a reindexar todo el corpus | US-04-04 lo elige, lo documenta como ADR y crea la tabla vectorial. Ninguna historia anterior asume su dimensión |
| Filtrar por tenant después de recuperar | Embeddings de otro tenant ya entraron en el proceso; basta un bug de orden para que acaben en el prompt | `.claude/docs/rag.md` lo prohíbe explícitamente. US-04-05 lo verifica con test de fuga vectorial |
| Chunking que corta a ciegas por longitud | Fragmentos sin sentido, citas inútiles y recall pobre | US-04-03 exige respetar límites semánticos antes que el corte por longitud |
| Coste del proveedor de embeddings durante el desarrollo | Iterar sale caro | Caché por hash de contenido (US-04-04) y proveedor simulado en los tests |

## Módulos de referencia

- `.claude/docs/rag.md` — parámetros fijados, aislamiento en el retrieval, ingesta, evaluación
- `.claude/docs/data.md` — columna `vector(N)`, índice HNSW, reindexado como migración
- `.claude/docs/backend.md` — async, timeouts, errores del proveedor
- `.claude/docs/quality.md` — tests no omitibles: retrieval bajo umbral y fuga entre tenants

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] Un documento subido llega a `listo` con sus chunks y vectores indexados
- [ ] El retrieval devuelve vacío por debajo del umbral, verificado por test
- [ ] Test de fuga vectorial: el tenant A no recupera chunks del B
- [ ] Evals con línea base registrada, para poder detectar regresiones después
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` y `mle-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — el epic procesa contenido de usuario que llegará al prompt
