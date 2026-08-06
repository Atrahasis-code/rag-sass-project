# US-05-05 · Historial de conversaciones

**Epic** E05 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-01 · **Bloquea a** US-06-04

## Historia

Como **usuario**, quiero **volver a una conversación anterior y seguir donde la dejé**, para
**no perder el hilo de un análisis que empecé otro día**.

## Criterios de aceptación

- **CA-1** · Dado que he conversado antes, cuando abro el chat, entonces veo la lista de mis
  conversaciones, la más reciente primero.
- **CA-2** · Dada una conversación de la lista, cuando la abro, entonces veo todos sus mensajes
  en orden, con sus citas.
- **CA-3** · Dada una conversación abierta, cuando escribo un mensaje nuevo, entonces continúa
  esa conversación en lugar de crear una nueva.
- **CA-4** · Dada una conversación nueva, cuando termina el primer intercambio, entonces recibe
  un título derivado de su contenido, no "Conversación sin título".
- **CA-5** · Dada una conversación, cuando la renombro, entonces el nuevo título persiste.
- **CA-6** · Dada una conversación, cuando la borro, entonces desaparece con sus mensajes, tras
  pedirme confirmación.
- **CA-7** · Dada una conversación del tenant A, cuando el tenant B pide su identificador,
  entonces recibe 403 o 404, nunca sus mensajes.
- **CA-8** · Dado que tengo muchas conversaciones, cuando recorro la lista, entonces se pagina y
  cada petición lleva su límite.
- **CA-9** · Dada una conversación con muchos mensajes, cuando la abro, entonces los mensajes se
  cargan de forma acotada y no de golpe.
- **CA-10** · Dado que no tengo ninguna conversación, cuando abro el chat, entonces veo un
  estado vacío que invita a empezar, con ejemplos de preguntas.
- **CA-11** · Dado un móvil, cuando abro el chat, entonces el historial es accesible sin ocupar
  la pantalla de forma permanente.
- **CA-12** · Dado que borro una conversación, cuando ocurre, entonces mi consumo mensual de
  consultas **no** disminuye.

## Alcance

**Incluye** · `GET /conversaciones` paginado, `GET /conversaciones/{id}/mensajes` paginado,
`PATCH` para renombrar, `DELETE` con borrado de mensajes, generación del título, panel de
historial en la interfaz, estados vacío, cargando y error.

**No incluye** · Buscar dentro del historial. Carpetas o etiquetas. Compartir o exportar la
conversación (US-06-04). Archivar sin borrar.

## Notas técnicas

- Las tablas `conversations` y `messages` las crea US-05-01; aquí se añaden los endpoints de
  lectura y gestión.
- Paginación por keyset, no por `OFFSET`: en una lista que crece, `OFFSET` se degrada con la
  profundidad (`.claude/docs/data.md`). Los mensajes se paginan hacia atrás desde el más
  reciente, que es como se leen.
- CA-4: el título sale del primer mensaje del usuario. Se puede derivar en el servidor sin
  llamar al modelo —las primeras palabras, recortadas— y eso basta; generar títulos con el LLM
  añade coste y latencia a cada conversación nueva por muy poco valor.
- CA-12 se apoya en US-01-07: el consumo de consultas es de flujo, acumulativo dentro del mes.
  Si borrar conversaciones devolviera cupo, la cuota sería trivial de saltar.
- El panel de historial vive en el shell del chat; en móvil se colapsa siguiendo el patrón de
  navegación de US-02-03.
- Las claves de la lista son los identificadores de conversación, nunca el índice.
- Estado del servidor con TanStack Query; el listado se invalida al crear o borrar.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_conversaciones.py` | Listado ordenado por recencia, paginado y con `LIMIT` |
| Integración | `apps/api/tests/integration/routers/test_conversaciones.py` | Abrir una conversación devuelve sus mensajes con sus citas |
| Integración | `apps/api/tests/integration/routers/test_conversaciones.py` | Renombrar persiste; borrar elimina la conversación y sus mensajes |
| Integración | `apps/api/tests/integration/routers/test_conversaciones.py` | El título se genera del primer mensaje |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El tenant B no lista, no lee, no renombra ni borra conversaciones del A |
| Integración | `apps/api/tests/integration/test_cuotas.py` | Borrar una conversación no devuelve cupo de consultas |
| Componente | `apps/web/src/app/(app)/chat/historial.test.tsx` | Estados vacío, cargando y error; borrar pide confirmación |
| E2E | `e2e/historial.spec.ts` | Conversar, salir, volver y continuar la misma conversación |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Paginación por keyset en listado y mensajes
- [ ] Toda query filtra por `tenant_id` y lleva `LIMIT`
- [ ] Borrar conversaciones no devuelve cupo de consultas
- [ ] Estados vacío, cargando y error implementados
- [ ] `code-reviewer` y `react-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — los endpoints exponen datos de tenant
