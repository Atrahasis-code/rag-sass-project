# Interfaz de chat

Aplica a la UI del asistente y su capa de streaming. Referencia estilo ChatGPT.

## Streaming

- Transporte: SSE desde FastAPI (`StreamingResponse`). WebSocket solo si aparece necesidad
  bidireccional real.
- Eventos tipados en el stream, no texto suelto:
  `token` · `citation` · `tool_call` · `done` · `error`.
- El error puede llegar **a mitad del stream**: la UI tiene que poder mostrar un fallo
  después de haber pintado texto. Es el caso que casi siempre se olvida.
- Cancelación real: `AbortController` en cliente y cancelación de la petición al proveedor en
  servidor, para no seguir pagando tokens que nadie va a leer.
- Reconexión con reintento acotado, sin duplicar los tokens ya recibidos.

## Render

- Markdown incremental tolerante a fragmentos incompletos: durante el streaming llegan bloques
  de código sin cerrar y tablas a medias.
- Sanitizar el markdown antes de renderizar. La salida del modelo es entrada no confiable:
  puede contener HTML o enlaces `javascript:`.
- Resaltado de sintaxis cargado dinámicamente, no en el bundle inicial.
- Autoscroll al final **solo si el usuario ya estaba abajo**. Si subió a leer, no arrastrarlo.
- Virtualizar la lista en conversaciones largas.

## Citas

- Cada afirmación con respaldo lleva una cita clicable con su `source_id`.
- Al pulsarla se abre el chunk de origen con el fragmento relevante destacado.
- Sin fuentes que superen el umbral, la UI lo muestra explícitamente como "no encontrado en
  tus datos" — no se presenta la respuesta como si estuviera respaldada.

## Estados

| Estado | Tratamiento |
|---|---|
| Ocioso | Input enfocable, historial visible |
| Enviando | Input bloqueado, botón pasa a "detener" |
| Streaming | Cursor de escritura, "detener" activo |
| Error | Mensaje accionable + reintentar, conservando lo ya escrito |
| Vacío | Ejemplos de preguntas sobre los datos reales del tenant |

Nunca perder lo que el usuario escribió por un fallo de red.

## Integración con analítica

- El asistente puede devolver un gráfico como parte de la respuesta: se renderiza con los
  mismos tokens de `.claude/docs/dataviz.md`, no con estilos propios del chat.
- Los datos del gráfico llegan como payload estructurado del backend, nunca parseados desde
  el texto generado por el modelo.

## Accesibilidad

- La región de mensajes es `aria-live="polite"`.
- Enter envía, Shift+Enter salto de línea. Escape cancela el streaming.
- Foco gestionado al enviar y al terminar la respuesta.
- Respetar `prefers-reduced-motion` en el efecto de escritura.

Skills: `frontend-patterns`, `frontend-a11y`, `make-interfaces-feel-better`.
