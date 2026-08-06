# US-05-03 · Interfaz de conversación

**Epic** E05 · **Prioridad** Must · **Talla** L
**Bloqueada por** US-05-01, US-02-04 · **Bloquea a** US-05-04, US-05-06

## Historia

Como **usuario**, quiero **escribir preguntas en lenguaje natural y ver la respuesta
aparecer**, para **conversar con mis datos como lo haría con una persona**.

## Contexto

La referencia de estilo es ChatGPT, según `CLAUDE.md` y `.claude/docs/chat-ui.md`. Ese módulo
fija el detalle: markdown incremental tolerante a fragmentos incompletos, sanitizado antes de
renderizar, autoscroll condicionado, virtualización en conversaciones largas y una tabla de
estados que la interfaz tiene que implementar entera.

## Criterios de aceptación

- **CA-1** · Dado que escribo una pregunta y pulso Enter, cuando se envía, entonces aparece en
  la conversación y la respuesta empieza a escribirse debajo.
- **CA-2** · Dado que pulso Shift+Enter, cuando ocurre, entonces se inserta un salto de línea y
  no se envía.
- **CA-3** · Dado que la respuesta llega por fragmentos, cuando se renderiza, entonces el
  markdown incompleto —un bloque de código sin cerrar, una tabla a medias— se muestra sin
  romper la pantalla.
- **CA-4** · Dada la salida del modelo, cuando se renderiza, entonces se sanea antes: nada de
  HTML ejecutable ni enlaces `javascript:`.
- **CA-5** · Dado que estoy al final de la conversación, cuando llegan tokens nuevos, entonces
  la vista sigue el texto automáticamente.
- **CA-6** · Dado que he subido a leer un mensaje anterior, cuando llegan tokens nuevos,
  entonces la vista **no** me arrastra al final.
- **CA-7** · Dado cada estado —ocioso, enviando, streaming, error, vacío—, cuando ocurre,
  entonces la interfaz lo refleja según la tabla de `.claude/docs/chat-ui.md`.
- **CA-8** · Dada una conversación vacía, cuando la abro, entonces veo ejemplos de preguntas
  sobre mis datos reales, no un lienzo en blanco.
- **CA-9** · Dado un fallo de red mientras escribo o al enviar, cuando ocurre, entonces no
  pierdo lo que había escrito.
- **CA-10** · Dado un lector de pantalla, cuando llega una respuesta, entonces la región de
  mensajes la anuncia de forma educada.
- **CA-11** · Dado `prefers-reduced-motion` activo, cuando se recibe la respuesta, entonces no
  hay efecto animado de escritura.
- **CA-12** · Dada una conversación muy larga, cuando la recorro, entonces la lista está
  virtualizada y el desplazamiento sigue siendo fluido.
- **CA-13** · Dado el resaltado de sintaxis de un bloque de código, cuando se necesita, entonces
  se carga bajo demanda y no forma parte del bundle inicial.
- **CA-14** · Dado un móvil, cuando uso el chat, entonces el campo de entrada queda accesible
  con el teclado abierto y la conversación sigue siendo legible.

## Alcance

**Incluye** · Pantalla de conversación, campo de entrada con sus atajos, lista de mensajes
virtualizada, renderizado de markdown incremental y sanitizado, autoscroll condicionado, los
cinco estados, estado vacío con ejemplos, accesibilidad de la región de mensajes.

**No incluye** · La representación de las citas (US-05-04). El botón de detener y el error a
mitad del stream (US-05-06). El panel de historial (US-05-05). Edición o reenvío de un mensaje
ya enviado.

## Notas técnicas

- Pantalla en `apps/web/src/app/(app)/chat/`. El área de mensajes es Client Component; el
  layout que la contiene, no.
- CA-3 es el punto difícil del render incremental: durante el streaming llegan bloques de
  código sin cerrar y tablas a medias. El renderizador tiene que tolerarlo sin lanzar y sin
  parpadear en cada token.
- CA-4 es de seguridad, no de estilo: la salida del modelo es entrada no confiable
  (`.claude/docs/chat-ui.md`). El saneado ocurre antes de renderizar, siempre, aunque el
  contenido venga de nuestro propio backend.
- CA-6 se implementa detectando si el usuario estaba al final antes de que llegara el token.
  Arrastrar a alguien que subió a leer es el fallo de usabilidad más común de un chat con
  streaming.
- CA-9: lo escrito no se limpia hasta que el envío se confirma. Nunca perder lo que el usuario
  escribió por un fallo de red (`.claude/docs/chat-ui.md`).
- La región de mensajes lleva `aria-live="polite"`; el foco se gestiona al enviar y al terminar
  la respuesta.
- Resaltado de sintaxis y cualquier dependencia pesada, con importación dinámica: el
  presupuesto sigue siendo <300 kB JS gzip por página.
- Las claves de la lista son los identificadores de mensaje, nunca el índice.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/chat/entrada.test.tsx` | Enter envía; Shift+Enter salta de línea; el texto sobrevive a un fallo de envío |
| Componente | `apps/web/src/app/(app)/chat/mensaje.test.tsx` | Markdown incompleto se renderiza sin romper |
| Componente | `apps/web/src/app/(app)/chat/mensaje.test.tsx` | HTML ejecutable y enlaces `javascript:` quedan neutralizados |
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Autoscroll solo si el usuario estaba al final |
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Los cinco estados de `.claude/docs/chat-ui.md` |
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Región `aria-live` educada; foco gestionado al enviar y al terminar |
| E2E | `e2e/chat-con-citas.spec.ts` | Pregunta real con respuesta en streaming (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Markdown saneado antes de renderizar, verificado por test
- [ ] Autoscroll condicionado al comportamiento del usuario
- [ ] Los cinco estados implementados
- [ ] Nunca se pierde lo escrito por un fallo
- [ ] Presupuesto de <300 kB JS gzip respetado, con resaltado cargado bajo demanda
- [ ] `code-reviewer` y `react-reviewer` ejecutados
