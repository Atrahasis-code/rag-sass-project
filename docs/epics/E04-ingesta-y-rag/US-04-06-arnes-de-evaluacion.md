# US-04-06 · Arnés de evaluación del retrieval

**Epic** E04 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-04-05 · **Bloquea a** —

## Historia

Como **desarrollador del pipeline**, quiero **medir la calidad del retrieval con números
reproducibles**, para **saber si un cambio en chunking, modelo o parámetros mejora o empeora
las respuestas, en vez de opinarlo**.

## Contexto

`.claude/docs/rag.md` lo exige: un cambio en chunking, modelo de embeddings, `top_k` o prompt
**no se mergea sin evals**. Sin esta historia esa regla es inaplicable, porque no hay con qué
medir.

Es también lo que hace que el pipeline se pueda ajustar sin pasar por la interfaz de chat:
iterar sobre recall@k tarda segundos; iterar conversando tarda minutos y se juzga a ojo.

## Criterios de aceptación

- **CA-1** · Dado el conjunto dorado, cuando lo inspecciono, entonces cada entrada tiene una
  pregunta y los `source_id` de los chunks que deberían recuperarse.
- **CA-2** · Dado el arnés, cuando lo ejecuto, entonces informa recall@k y MRR sobre el conjunto
  dorado.
- **CA-3** · Dado el arnés, cuando lo ejecuto dos veces sobre el mismo corpus y la misma
  configuración, entonces obtengo los mismos números.
- **CA-4** · Dada una ejecución, cuando termina, entonces sus resultados quedan registrados con
  la versión de configuración —modelo, tamaño de chunk, solapamiento, `top_k`, umbral— para
  poder comparar entre versiones.
- **CA-5** · Dado un cambio que empeora el recall por debajo de la línea base registrada, cuando
  se ejecuta el arnés, entonces el resultado lo señala de forma inequívoca.
- **CA-6** · Dado el conjunto dorado, cuando se ejecuta, entonces incluye preguntas cuya
  respuesta **no** está en el corpus, y se verifica que el retrieval devuelve vacío en ellas.
- **CA-7** · Dado el corpus de evaluación, cuando se prepara, entonces pertenece a un tenant de
  prueba y no contamina datos de desarrollo.
- **CA-8** · Dado el arnés, cuando se ejecuta, entonces corre dentro del contenedor `api` con un
  comando documentado, como el resto de las herramientas del proyecto.
- **CA-9** · Dada una métrica de generación, cuando se mide, entonces se comprueba que la
  respuesta lleva citas válidas y que sus `source_id` existen.

## Alcance

**Incluye** · Conjunto dorado versionado con su corpus, ejecutor de evaluación, métricas de
retrieval (recall@k, MRR), comprobación de citas válidas, registro por versión de
configuración, comando documentado, línea base inicial.

**No incluye** · Evaluación de la calidad de redacción con un modelo como juez: caro, lento y
difícil de hacer reproducible. Evaluación automática en cada commit — el arnés se ejecuta
cuando se toca el pipeline, que es cuando aporta. Interfaz gráfica de resultados.

## Notas técnicas

- Corpus y conjunto dorado en `apps/api/tests/evals/`, versionados y pequeños: media docena de
  documentos y del orden de veinte preguntas bastan para detectar regresiones. Un conjunto
  enorme no se mantiene y acaba ignorado.
- CA-6 es la parte que casi siempre falta en un conjunto dorado: preguntas sin respuesta en el
  corpus. Sin ellas no se puede detectar que un cambio de umbral ha vuelto el sistema
  crédulo — que es el fallo que destruye la confianza en un producto de analítica
  (`.claude/docs/rag.md`).
- El registro por versión (CA-4) es lo que convierte los números en una serie temporal: una
  medición aislada no dice si algo empeoró.
- El arnés usa el proveedor de embeddings simulado o uno real según configuración. Por defecto,
  simulado: los evals deben poder ejecutarse sin gastar.
- Métricas: **recall@k** —cuántos de los chunks esperados aparecen entre los k recuperados— y
  **MRR** —cómo de arriba aparece el primero relevante—. Ambas en `.claude/docs/rag.md`.
- CA-9 conecta con el invariante 2: una respuesta con `source_id` inventados es peor que una
  sin citas, porque parece verificable y no lo es.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/evals/test_metricas.py` | recall@k y MRR calculados correctamente sobre casos conocidos a mano |
| Unitario | `apps/api/tests/unit/evals/test_metricas.py` | Preguntas sin respuesta esperada: recuperar algo cuenta como fallo |
| Integración | `apps/api/tests/evals/test_arnes.py` | El arnés completo corre sobre el corpus y produce métricas reproducibles |
| Integración | `apps/api/tests/evals/test_arnes.py` | Dos ejecuciones idénticas dan los mismos números |
| Integración | `apps/api/tests/evals/test_arnes.py` | La validación de citas detecta un `source_id` inexistente |
| Fuga entre tenants | `apps/api/tests/evals/test_arnes.py` | El corpus de evaluación vive en su tenant de prueba y no se mezcla |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Conjunto dorado versionado, con preguntas sin respuesta incluidas
- [ ] Línea base de recall@k y MRR registrada
- [ ] Comando de ejecución documentado en `CLAUDE.md` o en el módulo correspondiente
- [ ] Los evals corren sin llamar al proveedor real por defecto
- [ ] `code-reviewer` y `mle-reviewer` ejecutados
