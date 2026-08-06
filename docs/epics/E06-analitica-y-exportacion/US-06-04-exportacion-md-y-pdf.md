# US-06-04 · Exportación a Markdown y PDF

**Epic** E06 · **Prioridad** Should · **Talla** M
**Bloqueada por** US-05-05 · **Bloquea a** —

## Historia

Como **usuario**, quiero **llevarme una respuesta larga fuera de la aplicación**, para
**compartirla o archivarla sin tener que copiar y pegar**.

## Contexto

El requisito pide exportar las respuestas largas o los resúmenes generados por el chat en un
formato portátil, PDF o Markdown. Se implementan **los dos**: Markdown es trivial una vez que
el contenido ya está en ese formato, y PDF es el que de verdad se comparte.

El detalle que hace útil la exportación en este producto concreto es que las citas viajen con
ella. Un informe exportado sin sus fuentes deja de ser verificable, que es justo lo que
distingue a este asistente.

## Criterios de aceptación

- **CA-1** · Dada una respuesta del asistente, cuando la exporto a Markdown, entonces obtengo un
  archivo con su contenido y el formato preservado.
- **CA-2** · Dada esa misma respuesta, cuando la exporto a PDF, entonces obtengo un documento
  legible, paginado y con el contenido completo.
- **CA-3** · Dada una respuesta con citas, cuando la exporto en cualquiera de los dos formatos,
  entonces las citas aparecen con el nombre del documento de origen y su referencia.
- **CA-4** · Dada una conversación completa, cuando la exporto, entonces incluye las preguntas y
  las respuestas en orden, con su fecha.
- **CA-5** · Dado un bloque de código o una tabla en la respuesta, cuando se exporta a PDF,
  entonces se ve legible y no se corta de forma que impida leerlo.
- **CA-6** · Dado el archivo exportado, cuando reviso su nombre, entonces identifica la
  conversación y la fecha, sin caracteres problemáticos para el sistema de archivos.
- **CA-7** · Dada una exportación en curso, cuando tarda, entonces veo un indicador y el control
  queda deshabilitado para no lanzarla dos veces.
- **CA-8** · Dado un fallo durante la exportación, cuando ocurre, entonces recibo un mensaje
  accionable con opción de reintentar.
- **CA-9** · Dada una conversación del tenant A, cuando el tenant B intenta exportarla, entonces
  recibe 403 o 404 y ningún contenido.
- **CA-10** · Dado el contenido exportado, cuando se genera, entonces se sanea igual que al
  renderizarlo en pantalla: la salida del modelo sigue siendo entrada no confiable.
- **CA-11** · Dada una conversación muy larga, cuando se exporta, entonces la operación está
  acotada y no bloquea la petición indefinidamente.

## Alcance

**Incluye** · Exportación de un mensaje concreto y de una conversación completa, generación de
Markdown, generación de PDF, inclusión de citas con su documento de origen, nombre de archivo
derivado, estados de carga y error en la interfaz.

**No incluye** · Exportar el dashboard o sus gráficos. Envío por correo. Exportación programada.
Plantillas o personalización del diseño del PDF.

## Notas técnicas

- El contenido de los mensajes ya está en Markdown, así que CA-1 es principalmente ensamblado:
  encabezado con el título de la conversación, mensajes en orden y una sección de fuentes.
- El PDF se genera **en el servidor**. Generarlo en el cliente añade una librería pesada al
  bundle y rompe el presupuesto de <300 kB gzip por un caso de uso ocasional.
- Antes de escribir un generador propio, buscar una implementación existente
  (`.claude/docs/quality.md`): convertir Markdown a PDF está resuelto.
- Las citas se leen de los mensajes persistidos (US-05-01), no del stream. Por eso la
  exportación funciona sobre conversaciones antiguas.
- Si un documento citado fue borrado, la referencia se conserva indicando que la fuente ya no
  está disponible, en coherencia con US-05-04 CA-5.
- CA-6: el nombre se construye a partir del título y la fecha, normalizado. El título lo escribe
  el usuario, así que nunca entra crudo en un nombre de archivo.
- CA-10: sanear también al exportar. Un enlace `javascript:` en un PDF es inofensivo, pero un
  Markdown exportado se abre en otras herramientas.
- CA-11: la generación es I/O y CPU; va en `run_in_threadpool` con un tope, para no bloquear el
  bucle de eventos (`.claude/docs/backend.md`).

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_exportacion.py` | El Markdown generado conserva formato y sección de fuentes |
| Unitario | `apps/api/tests/unit/services/test_exportacion.py` | Las citas incluyen el documento de origen; fuente borrada se marca como no disponible |
| Unitario | `apps/api/tests/unit/services/test_exportacion.py` | El nombre de archivo se normaliza a partir de un título con caracteres problemáticos |
| Integración | `apps/api/tests/integration/routers/test_exportacion.py` | El PDF se genera y contiene el texto de la conversación |
| Integración | `apps/api/tests/integration/routers/test_exportacion.py` | Contenido con HTML o enlaces `javascript:` sale saneado |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El tenant B no puede exportar conversaciones del A |
| Componente | `apps/web/src/app/(app)/chat/exportar.test.tsx` | Estado de carga, control deshabilitado y error con reintento |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Las citas viajan en los dos formatos
- [ ] PDF generado en el servidor, sin engordar el bundle
- [ ] Contenido saneado también al exportar
- [ ] Nombres de archivo normalizados
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la exportación expone contenido de documentos
