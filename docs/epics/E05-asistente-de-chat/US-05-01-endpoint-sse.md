# US-05-01 · Endpoint de chat con streaming SSE

**Epic** E05 · **Prioridad** Must · **Talla** L
**Bloqueada por** US-04-05 · **Bloquea a** US-05-02, US-05-03, US-05-05, US-05-07

## Historia

Como **usuario**, quiero **que la respuesta empiece a aparecer enseguida en vez de llegar de
golpe al final**, para **saber que el asistente está trabajando y poder leer mientras escribe**.

## Contexto

`.claude/docs/chat-ui.md` fija el transporte —SSE desde FastAPI, con WebSocket solo si aparece
necesidad bidireccional real— y los eventos tipados: `token`, `citation`, `tool_call`, `done`,
`error`. Eventos tipados y no texto suelto, porque una cita o un error necesitan estructura que
un flujo de texto plano no puede transportar.

Esta historia define ese contrato. Las cuatro historias que la siguen lo consumen.

## Criterios de aceptación

- **CA-1** · Dada una pregunta, cuando la envío, entonces la respuesta llega como stream SSE y
  el primer token sale sin esperar a que se genere la respuesta completa.
- **CA-2** · Dado el stream, cuando lo consumo, entonces cada mensaje es un evento tipado:
  `token`, `citation`, `done` o `error`.
- **CA-3** · Dado un stream que termina bien, cuando finaliza, entonces cierra con un evento
  `done` que incluye los identificadores del mensaje y de la conversación.
- **CA-4** · Dado un fallo antes de emitir ningún token, cuando ocurre, entonces se emite un
  evento `error` con mensaje accionable y sin detalle interno.
- **CA-5** · Dada una pregunta, cuando se procesa, entonces el retrieval se ejecuta acotado al
  `tenant_id` del token, nunca a uno enviado por el cliente.
- **CA-6** · Dado un tenant sin documentos indexados, cuando pregunta, entonces recibe un stream
  válido que termina correctamente, no un error.
- **CA-7** · Dada la llamada al proveedor de LLM, cuando se realiza, entonces es asíncrona y
  tiene timeout explícito.
- **CA-8** · Dada una conversación existente, cuando envío un mensaje, entonces se asocia a ella
  y se persiste junto con la respuesta y sus citas.
- **CA-9** · Dado un mensaje sin conversación, cuando lo envío, entonces se crea una nueva y su
  identificador vuelve en el stream.
- **CA-10** · Dado el endpoint, cuando lo llama un usuario no autenticado, entonces recibe `401`
  antes de ejecutar ningún retrieval ni llamada al proveedor.
- **CA-11** · Dada una pregunta vacía o excesivamente larga, cuando llega, entonces se rechaza
  con `422` antes de gastar recursos.

## Alcance

**Incluye** · `POST /chat` con `StreamingResponse`, contrato de eventos tipados, orquestación
retrieval → prompt → proveedor → stream, persistencia del mensaje y sus citas, tablas
`conversations` y `messages` con su migración, timeouts.

**No incluye** · El contenido del prompt y la regla de "no encontrado" (US-05-02). La interfaz
(US-05-03). Cancelación (US-05-06). Rate limiting y presupuesto de tokens (US-05-07). Historial
navegable (US-05-05, que consume estas tablas).

## Notas técnicas

- Router en `apps/api/src/routers/chat.py`, servicio en `services/chat.py`. El router valida,
  delega y devuelve; la orquestación vive en el servicio (`.claude/docs/backend.md`).
- Tablas: `conversations` (`id`, `tenant_id`, `titulo`, `creado_en`, `actualizado_en`) y
  `messages` (`id`, `tenant_id`, `conversation_id`, `rol`, `contenido`, `citas`, `creado_en`).
  Índices que empiezan por `tenant_id`.
- Las citas se persisten con el mensaje. Si solo viven en el stream, al recargar la
  conversación las respuestas antiguas se quedan sin fuentes y el invariante 2 se incumple en
  el historial.
- El evento `citation` viaja por el stream y también se guarda: el cliente lo pinta al vuelo y
  la recarga lo recupera de la base.
- `tool_call` está en el contrato de `.claude/docs/chat-ui.md`; no se emite en este alcance,
  pero el tipo se define para no romper el contrato si se añade después.
- Timeout explícito y llamada asíncrona al proveedor. La clave viene de la configuración
  validada en US-00-02.
- El error a mitad del stream se define aquí como evento y se implementa en US-05-06.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_chat_stream.py` | Llegan eventos `token` y el stream cierra con `done` |
| Integración | `apps/api/tests/integration/routers/test_chat_stream.py` | Fallo previo al primer token → evento `error` sin detalle interno |
| Integración | `apps/api/tests/integration/routers/test_chat_stream.py` | El mensaje y sus citas quedan persistidos al terminar |
| Integración | `apps/api/tests/integration/routers/test_chat_stream.py` | Tenant sin documentos → stream válido que termina bien |
| Integración | `apps/api/tests/integration/routers/test_chat_stream.py` | Pregunta vacía o demasiado larga → 422 sin llamar al proveedor |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El retrieval del chat usa el tenant del token, no uno del cuerpo |
| Frontend ↔ API | `apps/web/tests/integration/chat-stream.test.ts` | Llegan eventos `token`, cierra con `done`, y un error a mitad se propaga |

El proveedor de LLM se simula en los tests; ninguno llama al real.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Contrato de eventos documentado junto al router
- [ ] Citas persistidas con el mensaje, no solo emitidas
- [ ] Timeout explícito en la llamada al proveedor
- [ ] Retrieval acotado por el tenant del token
- [ ] `code-reviewer` y `fastapi-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — entrada de usuario que llega al prompt del LLM
