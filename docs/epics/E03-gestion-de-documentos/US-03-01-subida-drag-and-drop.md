# US-03-01 · Subida por arrastrar y soltar

**Epic** E03 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-02-03, US-03-03 · **Bloquea a** US-03-02

## Historia

Como **usuario**, quiero **arrastrar mis archivos a la aplicación para subirlos**, para
**no tener que buscarlos en un diálogo del sistema cada vez**.

## Criterios de aceptación

- **CA-1** · Dado que arrastro un archivo sobre la zona de subida, cuando pasa por encima,
  entonces la zona indica visualmente que soltarlo tendrá efecto.
- **CA-2** · Dado que suelto un archivo compatible, cuando se procesa, entonces empieza la
  subida y veo su progreso real en porcentaje.
- **CA-3** · Dado que no puedo o no quiero arrastrar, cuando uso el botón de la zona, entonces
  se abre el selector de archivos del sistema y el resultado es idéntico.
- **CA-4** · Dado que suelto varios archivos a la vez, cuando se procesan, entonces cada uno
  tiene su propia línea de progreso y un fallo en uno no cancela los demás.
- **CA-5** · Dada una subida en curso, cuando la cancelo, entonces se aborta la petición y no
  queda ni registro ni fichero a medias.
- **CA-6** · Dado que la subida termina, cuando se confirma, entonces el documento aparece en
  la tabla con estado inicial, sin recargar la página.
- **CA-7** · Dado que suelto un archivo fuera de la zona de subida, cuando ocurre, entonces el
  navegador **no** lo abre en una pestaña.
- **CA-8** · Dado que navego con teclado, cuando llego a la zona de subida, entonces es
  alcanzable, tiene foco visible y se activa con Enter o Espacio.
- **CA-9** · Dado un lector de pantalla, cuando una subida empieza y termina, entonces se
  anuncia el cambio de estado.
- **CA-10** · Dado un móvil, cuando abro la pantalla, entonces la zona sigue siendo usable
  mediante el selector, aunque arrastrar no aplique.

## Alcance

**Incluye** · Componente de zona de subida, selector alternativo, progreso real por archivo,
cancelación, subida múltiple, integración con la tabla de US-03-04, accesibilidad de la zona.

**No incluye** · La validación de formato y tamaño (US-03-02, que se apoya en este componente).
El endpoint de subida (US-03-03). Reanudar subidas interrumpidas. Subida por carpeta.

## Notas técnicas

- Componente en `apps/web/src/app/(app)/documentos/zona-de-subida.tsx`, Client Component: hace
  falta estado y manejadores de evento.
- CA-2 exige progreso **real**: `XMLHttpRequest` con su evento de progreso o `fetch` con stream
  de subida. Una barra falsa que avanza sola miente al usuario cuando la red va lenta, que es
  justo cuando la barra importa.
- CA-5 con `AbortController`, el mismo patrón que usa el chat para cancelar el streaming
  (`.claude/docs/chat-ui.md`).
- CA-7 requiere cancelar los eventos de arrastre a nivel de documento: por defecto, soltar un
  PDF en cualquier parte de la página hace que el navegador lo abra y el usuario pierde la
  pantalla.
- El listado de documentos es estado del servidor: TanStack Query, invalidando la consulta al
  terminar la subida. No se duplica en un store de cliente (`.claude/docs/frontend.md`).
- Los componentes de progreso y estado salen de US-02-04.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/documentos/zona-de-subida.test.tsx` | Estado visual al arrastrar por encima y al salir |
| Componente | `apps/web/src/app/(app)/documentos/zona-de-subida.test.tsx` | El selector alternativo produce el mismo resultado que soltar |
| Componente | `apps/web/src/app/(app)/documentos/zona-de-subida.test.tsx` | Varios archivos: progreso independiente; el fallo de uno no cancela el resto |
| Componente | `apps/web/src/app/(app)/documentos/zona-de-subida.test.tsx` | Cancelar aborta la petición y limpia la línea de progreso |
| Componente | `apps/web/src/app/(app)/documentos/zona-de-subida.test.tsx` | Alcanzable por teclado; cambios de estado anunciados |
| E2E | `e2e/ingesta-de-documento.spec.ts` | Subida real que aparece en la tabla sin recargar (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Progreso real, no simulado
- [ ] Cancelación efectiva, sin residuos
- [ ] Soltar fuera de la zona no abre el archivo en el navegador
- [ ] Zona alcanzable y usable solo con teclado
- [ ] `code-reviewer` y `react-reviewer` ejecutados
