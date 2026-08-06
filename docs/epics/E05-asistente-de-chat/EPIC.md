# E05 · Asistente de chat

**Estado** Pendiente · **Historias** 7 · **Depende de** E04

## Objetivo

Que el usuario pueda conversar en lenguaje natural sobre sus documentos, con respuestas que
llegan en streaming, citan sus fuentes y admiten no saber cuando el retrieval no encuentra
nada.

## Requisitos de usuario cubiertos

- **Interfaz de conversación** — chat fluido, estilo ChatGPT, con preguntas en lenguaje natural.
- **Consultas contextuales** — respuestas basadas estrictamente en el contenido de los
  documentos subidos, evitando alucinaciones.
- **Transparencia de fuentes** — cada respuesta indica de qué documento se extrajo la
  información.
- **Historial de chat** — acceder a conversaciones pasadas y retomarlas donde se dejaron.

## Alcance

**Incluye**

- Endpoint de chat con streaming SSE y eventos tipados
- Prompt anclado al contexto recuperado, con negativa explícita cuando no hay fuentes
- Interfaz de conversación con markdown incremental y sanitizado
- Citas clicables que abren el fragmento de origen
- Historial: listar, retomar, renombrar y borrar conversaciones
- Cancelación real y manejo del error a mitad del stream
- Límite de peticiones y presupuesto de tokens

**No incluye**

- El retrieval (E04): este epic lo consume
- Gráficos generados por el asistente. `.claude/docs/chat-ui.md` prevé que el asistente pueda
  devolver un gráfico como payload estructurado; se deja fuera del alcance de portafolio y, si
  se retoma, entra por E06 con los mismos tokens de `dataviz`
- Adjuntar un archivo dentro de la conversación: los documentos se suben en E03
- Compartir conversaciones, plantillas de preguntas, voz

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-05-01](US-05-01-endpoint-sse.md) | Endpoint de chat con streaming SSE | Must | L | US-04-05 |
| [US-05-02](US-05-02-respuesta-anclada.md) | Respuesta anclada al contexto | Must | M | US-05-01 |
| [US-05-03](US-05-03-interfaz-de-conversacion.md) | Interfaz de conversación | Must | L | US-05-01, US-02-04 |
| [US-05-04](US-05-04-citas-clicables.md) | Citas clicables con fragmento de origen | Must | M | US-05-03, US-04-03 |
| [US-05-05](US-05-05-historial-de-conversaciones.md) | Historial de conversaciones | Must | M | US-05-01 |
| [US-05-06](US-05-06-cancelacion-y-error-en-stream.md) | Cancelación y error a mitad del stream | Must | M | US-05-03 |
| [US-05-07](US-05-07-limite-de-peticiones.md) | Límite de peticiones y presupuesto de tokens | Must | M | US-05-01, US-01-07 |

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | La conversación, sus mensajes y el retrieval que la alimenta están acotados por `tenant_id`. Test de fuga por endpoint |
| 2 · Citas siempre | US-05-04: toda afirmación con respaldo lleva su `source_id`, y hay test que verifica que los identificadores existen |
| 3 · Sin resultados no se inventa | US-05-02: por debajo del umbral se dice explícitamente que no se encontró, en lugar de rellenar con conocimiento del modelo |
| 4 · Sobre de respuesta uniforme | Los endpoints no-stream usan el sobre; el stream usa eventos tipados, y su contrato se define en US-05-01 |

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| El error llega a mitad del stream, con texto ya pintado | Es el caso que casi siempre se olvida y deja la interfaz mintiendo | US-05-06 lo trata como historia propia, no como detalle de la UI |
| El modelo responde de memoria cuando el retrieval no da nada | Rompe el invariante 3 y destruye la confianza en el producto | US-05-02 lo cubre con prompt y con test explícito |
| Inyección de prompt desde el contenido de un documento subido | Un documento puede contener instrucciones dirigidas al modelo | US-05-02 separa instrucciones de contexto y `security-reviewer` revisa el epic |
| Markdown del modelo renderizado sin sanear | La salida del modelo es entrada no confiable: puede traer HTML o enlaces `javascript:` | US-05-03 sanea antes de renderizar, con test |
| Cancelar en cliente sin cancelar en servidor | Se siguen pagando tokens que nadie va a leer | US-05-06 exige cancelación en ambos extremos |

## Módulos de referencia

- `.claude/docs/chat-ui.md` — streaming, render, citas, estados, accesibilidad
- `.claude/docs/rag.md` — reglas de generación y de contexto insuficiente
- `.claude/docs/backend.md` — SSE, async, rate limiting del endpoint de chat
- `.claude/docs/frontend.md` — frontera servidor/cliente, listas, rendimiento
- `.claude/docs/quality.md` — tests no omitibles del chat

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] E2E de pregunta al asistente con citas en verde (flujo crítico)
- [ ] Test de respuesta "no encontrado" cuando el retrieval no supera el umbral
- [ ] Test de error a mitad del stream
- [ ] Test de fuga por cada endpoint del epic
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` y `react-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — entrada de usuario que llega al prompt del LLM
