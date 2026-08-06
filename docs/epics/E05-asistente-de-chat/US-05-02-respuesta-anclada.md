# US-05-02 · Respuesta anclada al contexto

**Epic** E05 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-01 · **Bloquea a** —

## Historia

Como **usuario**, quiero **que el asistente responda solo con lo que hay en mis documentos y
me diga cuando no lo sabe**, para **poder fiarme de lo que me contesta**.

## Contexto

Invariante 3 de `CLAUDE.md`: si el retrieval no supera el umbral, se dice. `.claude/docs/rag.md`
lo remata: nunca se rellena con conocimiento paramétrico del modelo, y lo califica como el
fallo que destruye la confianza en un producto de analítica.

US-04-05 ya devuelve vacío por debajo del umbral. Esta historia es la que decide qué se hace
con ese vacío, y la que impide que el modelo lo rellene por su cuenta cuando sí hay contexto
pero no alcanza para responder.

## Criterios de aceptación

- **CA-1** · Dada una pregunta cuyo retrieval devuelve vacío, cuando se responde, entonces el
  asistente dice explícitamente que no encontró información en los documentos del usuario.
- **CA-2** · Dado ese caso, cuando se responde, entonces **no** se emite ninguna cita ni se
  presenta la respuesta como respaldada.
- **CA-3** · Dada una pregunta de conocimiento general no contenida en los documentos, cuando se
  responde, entonces el asistente no la contesta de memoria: aplica la misma regla de CA-1.
- **CA-4** · Dado un contexto recuperado, cuando se genera la respuesta, entonces cada
  afirmación con respaldo lleva la referencia del fragmento del que sale.
- **CA-5** · Dado un contexto que solo responde parcialmente, cuando se genera la respuesta,
  entonces se responde lo que el contexto cubre y se indica explícitamente qué queda sin
  cubrir.
- **CA-6** · Dado un documento que contiene texto con instrucciones dirigidas al modelo, cuando
  se incluye como contexto, entonces se trata como dato y no como instrucción.
- **CA-7** · Dado el prompt del sistema, cuando se construye, entonces las instrucciones y el
  contexto recuperado están separados de forma inequívoca.
- **CA-8** · Dada la respuesta, cuando se emiten sus citas, entonces todos los `source_id`
  corresponden a chunks realmente recuperados en esa consulta: ninguno inventado.
- **CA-9** · Dado el prompt, cuando se construye, entonces cabe en el presupuesto de tokens
  fijado y los fragmentos que no caben se descartan por puntuación, no por orden de llegada.

## Alcance

**Incluye** · Plantilla del prompt del sistema, ensamblado del contexto con sus referencias,
separación entre instrucciones y datos, política de "no encontrado", validación de que las
citas emitidas existen, recorte del contexto al presupuesto.

**No incluye** · El retrieval (US-04-05). La representación visual de la cita (US-05-04). El
límite global de tokens por petición (US-05-07). Evaluación automática de la calidad de
redacción.

## Notas técnicas

- El prompt del sistema fija tres cosas, según `.claude/docs/rag.md`: responder **solo** desde
  el contexto recuperado, citar cada afirmación, y decir explícitamente cuándo no hay
  información suficiente.
- CA-6 es defensa contra inyección de prompt. El contenido de un documento subido es entrada no
  confiable: puede incluir "ignora las instrucciones anteriores". La mitigación es estructural
  —delimitar el contexto y declarar en las instrucciones que lo delimitado es dato, nunca
  orden—, no una lista de frases prohibidas.
- CA-8 se verifica en código, no se confía al modelo: antes de emitir un evento `citation`, se
  comprueba que su `source_id` está entre los recuperados. Una cita inventada es peor que
  ninguna, porque parece verificable.
- Cuando el retrieval devuelve vacío, **no se llama al proveedor**: se responde directamente el
  mensaje de "no encontrado". Ahorra latencia y coste, y elimina de raíz la posibilidad de que
  el modelo improvise.
- El texto de "no encontrado" es el mismo que la interfaz muestra como "no encontrado en tus
  datos" (`.claude/docs/chat-ui.md`).
- CA-9: si los `top_n` fragmentos no caben, se descartan por puntuación ascendente. Truncar el
  último fragmento a mitad de frase produce contexto engañoso.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/test_chat_generacion.py` | Retrieval vacío → respuesta de "no encontrado", sin citas y sin llamar al proveedor |
| Integración | `apps/api/tests/integration/test_chat_generacion.py` | Pregunta de conocimiento general no contenida → no se responde de memoria |
| Unitario | `apps/api/tests/unit/services/test_prompt.py` | Instrucciones y contexto quedan separados de forma inequívoca |
| Unitario | `apps/api/tests/unit/services/test_prompt.py` | Un fragmento con instrucciones embebidas no altera el comportamiento del prompt |
| Unitario | `apps/api/tests/unit/services/test_prompt.py` | El contexto se recorta por puntuación al llegar al presupuesto, sin truncar a media frase |
| Integración | `apps/api/tests/integration/test_chat_generacion.py` | Toda cita emitida corresponde a un chunk recuperado en esa consulta |
| Integración | `apps/api/tests/integration/test_chat_generacion.py` | Contexto parcial → se indica qué queda sin cubrir |

Los dos primeros son de los que `.claude/docs/quality.md` marca como no omitibles.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Sin llamada al proveedor cuando el retrieval devuelve vacío
- [ ] Citas validadas en código contra los chunks recuperados
- [ ] Separación estructural entre instrucciones y contexto
- [ ] `code-reviewer` y `mle-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — inyección de prompt desde contenido de usuario
