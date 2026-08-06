# US-03-04 · Tabla de documentos con estado en tiempo real

**Epic** E03 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-03-03, US-02-04 · **Bloquea a** —

## Historia

Como **usuario**, quiero **ver mis documentos y en qué punto del procesamiento está cada uno**,
para **saber cuándo puedo empezar a preguntar sobre ellos**.

## Contexto

El requisito pide indicador de estado en tiempo real: subiendo, procesando IA, listo, error.
El enum lo define US-03-03 y lo alimenta E04. Esta historia es la superficie que lo muestra.

Vectorizar un documento tarda; sin este indicador el usuario pregunta al asistente por un
documento que todavía no está indexado, no obtiene resultados y concluye que el producto no
funciona.

## Criterios de aceptación

- **CA-1** · Dado que tengo documentos, cuando abro la pantalla, entonces veo una tabla con
  nombre, tamaño, fecha de subida y estado de cada uno.
- **CA-2** · Dado un documento en proceso, cuando su estado cambia en el servidor, entonces la
  tabla lo refleja sin que yo recargue la página.
- **CA-3** · Dado un documento en estado de error, cuando lo miro, entonces veo un motivo
  comprensible y la opción de reintentar o eliminarlo.
- **CA-4** · Dado un documento en estado `listo`, cuando lo miro, entonces se indica que ya se
  puede consultar en el asistente.
- **CA-5** · Dado que no tengo ningún documento, cuando abro la pantalla, entonces veo un
  estado vacío que explica qué hacer, no una tabla en blanco.
- **CA-6** · Dado que la lista está cargando, cuando entro, entonces veo un skeleton con la
  forma de la tabla, sin salto de layout al llegar los datos.
- **CA-7** · Dado un fallo al cargar la lista, cuando ocurre, entonces veo un mensaje accionable
  con opción de reintentar.
- **CA-8** · Dado que tengo muchos documentos, cuando recorro la lista, entonces se pagina y
  cada petición lleva su límite.
- **CA-9** · Dado que todos mis documentos están en estado terminal, cuando pasa el tiempo,
  entonces la aplicación deja de pedir actualizaciones al servidor.
- **CA-10** · Dado un móvil, cuando abro la tabla, entonces es legible y desplaza dentro de su
  contenedor, sin arrastrar la página.
- **CA-11** · Dado un lector de pantalla, cuando un documento cambia de estado, entonces el
  cambio se anuncia de forma educada.

## Alcance

**Incluye** · Tabla de documentos, indicador de estado con texto e icono, actualización
automática mientras haya documentos no terminales, estados vacío, cargando y error, paginación,
acción de reintento, integración con la subida de US-03-01.

**No incluye** · Filtros, orden ni búsqueda. Vista de detalle del documento. Descarga del
original.

## Notas técnicas

- Pantalla en `apps/web/src/app/(app)/documentos/`. La tabla es Server Component para la carga
  inicial; la parte que se actualiza sola es Client Component con TanStack Query
  (`.claude/docs/frontend.md`).
- **Estrategia de actualización**: sondeo con TanStack Query, solo mientras existan documentos
  en estado no terminal, y detenido cuando todos llegan a `listo` o `error` (CA-9). Se elige
  sondeo y no SSE porque el estado cambia pocas veces por documento y un canal permanente por
  usuario para eso no compensa; el streaming se reserva para el chat, donde sí lo justifica la
  frecuencia.
- CA-9 no es una optimización menor: sin la condición de parada, cada pestaña abierta consulta
  la API indefinidamente.
- El estado se comunica con texto e icono, no solo con color.
- Skeleton y estados vacío/error salen de US-02-04.
- La lista es estado del servidor: no se duplica en un store de cliente. La clave de cada fila
  es el identificador del documento, nunca el índice (`.claude/docs/frontend.md`).
- El contenedor de la tabla lleva desplazamiento propio (US-02-03, CA-7).

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/documentos/tabla.test.tsx` | Cada estado se pinta con texto e icono, no solo color |
| Componente | `apps/web/src/app/(app)/documentos/tabla.test.tsx` | Estado vacío, cargando y error con reintento |
| Componente | `apps/web/src/app/(app)/documentos/tabla.test.tsx` | El estado de error muestra motivo y ofrece reintentar o eliminar |
| Unitario | `apps/web/src/app/(app)/documentos/use-documentos.test.ts` | El sondeo se detiene cuando todos los documentos están en estado terminal |
| Frontend ↔ API | `apps/web/tests/integration/documentos.test.ts` | El listado real respeta el sobre uniforme y su `meta` de paginación |
| E2E | `e2e/ingesta-de-documento.spec.ts` | Subir un documento y verlo pasar a `listo` sin recargar (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] El sondeo se detiene con todos los documentos en estado terminal, verificado por test
- [ ] Estados vacío, cargando y error implementados
- [ ] Estado comunicado con texto además de color
- [ ] Legible en móvil, con desplazamiento contenido en la tabla
- [ ] `code-reviewer` y `react-reviewer` ejecutados
