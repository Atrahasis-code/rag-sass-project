# US-05-04 · Citas clicables con fragmento de origen

**Epic** E05 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-03, US-04-03 · **Bloquea a** —

## Historia

Como **usuario**, quiero **pulsar una cita y ver el fragmento exacto del que salió la
respuesta**, para **comprobar por mí mismo que la información es correcta**.

## Contexto

Invariante 2 de `CLAUDE.md`: toda respuesta del asistente devuelve sus fuentes con `source_id`.
`.claude/docs/chat-ui.md` concreta la experiencia: cada afirmación con respaldo lleva una cita
clicable, al pulsarla se abre el chunk de origen con el fragmento relevante destacado, y sin
fuentes que superen el umbral la interfaz lo muestra explícitamente como "no encontrado en tus
datos".

Es la historia que cumple visiblemente el requisito de transparencia de fuentes. Todo lo que
US-04-03 guardó como metadato existe para esto.

## Criterios de aceptación

- **CA-1** · Dada una respuesta con respaldo, cuando se muestra, entonces sus afirmaciones
  llevan citas visibles y clicables.
- **CA-2** · Dado que pulso una cita, cuando se abre, entonces veo el fragmento de origen con la
  parte relevante destacada y el nombre del documento.
- **CA-3** · Dada la cita abierta, cuando la cierro, entonces vuelvo a la conversación en el
  mismo punto y el foco regresa a la cita que pulsé.
- **CA-4** · Dada una respuesta sin fuentes que superen el umbral, cuando se muestra, entonces
  la interfaz lo indica explícitamente como no encontrado en los datos del usuario, sin
  presentarla como respaldada.
- **CA-5** · Dada una cita cuyo documento fue eliminado, cuando la pulso, entonces se indica que
  la fuente ya no está disponible, sin romper la pantalla.
- **CA-6** · Dada una conversación antigua que recargo, cuando la abro, entonces sus citas
  siguen presentes y siguen siendo clicables.
- **CA-7** · Dada una cita, cuando navego con teclado, entonces es alcanzable, tiene foco
  visible y se activa con Enter.
- **CA-8** · Dada una cita, cuando la lee un lector de pantalla, entonces se anuncia como
  referencia a un documento, no como un número suelto sin contexto.
- **CA-9** · Dado el contenido del fragmento mostrado, cuando se renderiza, entonces se sanea
  igual que el resto del contenido del chat.
- **CA-10** · Dado un móvil, cuando pulso una cita, entonces el fragmento se muestra de forma
  usable en pantalla pequeña.
- **CA-11** · Dada una cita, cuando se solicita su fragmento, entonces la petición está acotada
  al `tenant_id` del usuario.

## Alcance

**Incluye** · Marca de cita en el mensaje, panel o diálogo con el fragmento de origen, resaltado
de la parte relevante, endpoint para recuperar el chunk por `source_id`, manejo de fuente no
disponible, mensaje explícito de "no encontrado", accesibilidad de la cita.

**No incluye** · Abrir el documento original completo o descargarlo. Navegar entre varias citas
sin cerrar el panel. Vista previa del PDF en su página.

## Notas técnicas

- El `source_id` viaja por el evento `citation` del stream (US-05-01) y queda persistido con el
  mensaje. Por eso CA-6 funciona: al recargar, las citas salen de la base, no del stream.
- `GET /chunks/{source_id}` devuelve contenido, título, posición y el rango a destacar, acotado
  por `tenant_id` (CA-11). Sin ese filtro, un `source_id` adivinado sería una fuga.
- La posición que guardó US-04-03 es lo que permite destacar el fragmento exacto dentro del
  chunk. Si no está, la cita abre el chunk entero y el usuario tiene que buscar a ojo.
- CA-5 se apoya en US-03-05: borrar un documento elimina sus chunks, así que la petición
  devolverá 404. La interfaz lo trata como estado previsto, no como error.
- El panel reutiliza el patrón de diálogo accesible de US-02-05: foco atrapado, Escape cierra,
  foco devuelto al disparador.
- CA-4 es la contraparte visible de US-05-02: el backend responde "no encontrado" y la interfaz
  lo presenta como tal, sin adornarlo para que parezca una respuesta normal.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/chat/cita.test.tsx` | La cita abre el fragmento con la parte relevante destacada |
| Componente | `apps/web/src/app/(app)/chat/cita.test.tsx` | Cerrar devuelve el foco a la cita pulsada |
| Componente | `apps/web/src/app/(app)/chat/cita.test.tsx` | Fuente eliminada → mensaje de no disponible, sin romper |
| Componente | `apps/web/src/app/(app)/chat/cita.test.tsx` | Alcanzable por teclado y anunciada con contexto |
| Componente | `apps/web/src/app/(app)/chat/mensaje.test.tsx` | Respuesta sin fuentes → se muestra como no encontrado, sin citas |
| Integración | `apps/api/tests/integration/routers/test_chunks.py` | El endpoint devuelve contenido, título y rango a destacar |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Un `source_id` de otro tenant devuelve 403/404, nunca el fragmento |
| E2E | `e2e/chat-con-citas.spec.ts` | Preguntar, recibir cita, pulsarla y ver el fragmento (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Toda respuesta con respaldo lleva citas clicables
- [ ] Las citas sobreviven a la recarga de una conversación antigua
- [ ] Fuente eliminada tratada como estado previsto
- [ ] Endpoint de fragmento acotado por `tenant_id`
- [ ] `code-reviewer` y `react-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — el endpoint expone contenido de documentos
