# US-05-06 · Cancelación y error a mitad del stream

**Epic** E05 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-03 · **Bloquea a** —

## Historia

Como **usuario**, quiero **poder detener una respuesta que ya no me interesa y entender qué
pasó si algo falla a mitad**, para **no quedarme mirando un texto que se corta sin explicación**.

## Contexto

`.claude/docs/chat-ui.md` señala este caso como el que casi siempre se olvida: el error puede
llegar **a mitad del stream**, y la interfaz tiene que poder mostrar un fallo después de haber
pintado texto. Una interfaz que solo sabe fallar antes del primer token deja al usuario con una
respuesta truncada que parece completa.

La cancelación tiene además una consecuencia de coste: cancelar solo en el cliente deja al
servidor generando tokens que nadie va a leer, y esos tokens se pagan.

## Criterios de aceptación

- **CA-1** · Dada una respuesta en curso, cuando el botón principal está en modo "detener" y lo
  pulso, entonces el streaming para de inmediato.
- **CA-2** · Dado que cancelo, cuando ocurre, entonces la petición al proveedor se cancela
  también en el servidor: no se siguen generando tokens.
- **CA-3** · Dado que cancelo, cuando termina, entonces el texto recibido hasta ese momento se
  conserva y se marca visiblemente como respuesta interrumpida.
- **CA-4** · Dado que pulso Escape durante el streaming, cuando ocurre, entonces equivale a
  cancelar.
- **CA-5** · Dado un error después de haber pintado texto, cuando llega el evento `error`,
  entonces se muestra el fallo debajo del texto ya recibido, sin borrarlo.
- **CA-6** · Dado ese error, cuando lo veo, entonces tengo la opción de reintentar, y al hacerlo
  se reenvía la misma pregunta.
- **CA-7** · Dado un corte de red a mitad del stream, cuando ocurre, entonces se reintenta un
  número acotado de veces sin duplicar los tokens ya recibidos.
- **CA-8** · Dado que la reconexión no funciona, cuando se agotan los reintentos, entonces se
  muestra el error como en CA-5, no un spinner indefinido.
- **CA-9** · Dado un mensaje interrumpido o fallido, cuando recargo la conversación, entonces se
  ve como interrumpido, no como una respuesta normal.
- **CA-10** · Dado que cancelo, cuando reviso mi consumo, entonces la consulta cuenta igual: se
  llegó a llamar al proveedor.
- **CA-11** · Dado un error a mitad del stream, cuando lo leo, entonces el mensaje es accionable
  y no contiene trazas ni detalles internos.

## Alcance

**Incluye** · Botón que alterna entre enviar y detener, cancelación en cliente y en servidor,
conservación del texto parcial, reintento acotado ante corte de red, presentación del error a
mitad del stream, reintento manual, persistencia del estado interrumpido.

**No incluye** · Reanudar exactamente donde se cortó. Cola de mensajes pendientes en el
cliente. Modo sin conexión.

## Notas técnicas

- `AbortController` en el cliente y cancelación de la petición al proveedor en el servidor
  (`.claude/docs/chat-ui.md`). Las dos mitades son necesarias: la primera sin la segunda solo
  oculta el gasto.
- El servidor detecta la desconexión del cliente y aborta la generación. En FastAPI, un
  `StreamingResponse` cuyo consumidor se va deja de recibir demanda; hay que propagar esa
  cancelación al cliente del proveedor, no solo dejar de escribir.
- CA-3 y CA-9 requieren guardar el mensaje parcial con una marca de interrumpido. Guardarlo como
  mensaje normal es peor que no guardarlo: el usuario vuelve días después y lo lee como una
  respuesta completa.
- CA-7: la reconexión lleva el índice del último token recibido para no repetirlos. Un reintento
  ingenuo duplica párrafos y el usuario ve el texto tartamudear.
- El reintento manual de CA-6 reenvía la misma pregunta como mensaje nuevo, sin duplicar el
  mensaje del usuario en la conversación.
- CA-10 evita un agujero obvio en la cuota: si cancelar no contara, cancelar tarde sería consumo
  gratis.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Detener corta el stream y conserva el texto parcial marcado |
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Escape equivale a detener |
| Componente | `apps/web/src/app/(app)/chat/conversacion.test.tsx` | Error tras texto pintado: el texto se conserva y aparece el fallo con reintento |
| Unitario | `apps/web/src/app/(app)/chat/use-stream.test.ts` | Reintento acotado tras corte, sin duplicar tokens recibidos |
| Unitario | `apps/web/src/app/(app)/chat/use-stream.test.ts` | Agotados los reintentos → estado de error, no espera indefinida |
| Integración | `apps/api/tests/integration/routers/test_chat_cancelacion.py` | Desconexión del cliente cancela la petición al proveedor |
| Integración | `apps/api/tests/integration/routers/test_chat_cancelacion.py` | El mensaje parcial se persiste marcado como interrumpido |
| Integración | `apps/api/tests/integration/test_cuotas.py` | Una consulta cancelada cuenta en el consumo |
| Frontend ↔ API | `apps/web/tests/integration/chat-stream.test.ts` | Un error a mitad del stream se propaga al cliente |

El test del error a mitad del stream es de los que `.claude/docs/quality.md` marca como no
omitibles.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Cancelación efectiva en cliente **y** en servidor, verificada por test
- [ ] Texto parcial conservado y marcado como interrumpido, también tras recargar
- [ ] Reintento sin duplicar tokens
- [ ] Mensajes de error accionables, sin detalle interno
- [ ] `code-reviewer` y `react-reviewer` ejecutados
