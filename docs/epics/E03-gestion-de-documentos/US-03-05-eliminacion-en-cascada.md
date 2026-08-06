# US-03-05 · Eliminación permanente en cascada

**Epic** E03 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-03-03 · **Bloquea a** —

## Historia

Como **usuario**, quiero **eliminar un documento y que desaparezca de verdad**, para
**estar seguro de que el asistente ya no puede usar su contenido**.

## Contexto

El requisito es explícito: eliminar debe borrar los datos **tanto del almacenamiento como de la
base de datos vectorial**. Es el criterio que separa un borrado real de uno cosmético.

El fallo que evita esta historia es concreto y grave: si los chunks y sus vectores sobreviven,
el asistente sigue citando un documento que el usuario cree eliminado. Eso es a la vez un
problema de privacidad y la forma más rápida de destruir la confianza en el producto.

## Criterios de aceptación

- **CA-1** · Dado un documento mío, cuando lo elimino, entonces desaparece de mi lista y
  recibo confirmación.
- **CA-2** · Dado el documento eliminado, cuando reviso el almacenamiento, entonces su fichero
  ya no existe.
- **CA-3** · Dado el documento eliminado, cuando consulto la tabla de chunks, entonces no queda
  ninguno suyo, ni sus vectores.
- **CA-4** · Dado el documento eliminado, cuando pregunto al asistente algo que solo estaba en
  ese documento, entonces el retrieval no lo alcanza y se responde "no encontrado".
- **CA-5** · Dado un documento en pleno procesamiento, cuando lo elimino, entonces el trabajo
  de ingesta se cancela o se descarta y no quedan chunks escribiéndose después del borrado.
- **CA-6** · Dado un documento del tenant A, cuando el tenant B intenta eliminarlo, entonces
  recibe 403 o 404 y el documento sigue intacto.
- **CA-7** · Dada una eliminación, cuando la confirmo, entonces libera cupo en la cuota de
  documentos.
- **CA-8** · Dado que el borrado falla a medias, cuando ocurre, entonces el documento no queda
  en un estado ambiguo: o se completa el borrado o queda marcado para reintento, y en ningún
  caso aparece como disponible con sus datos ya borrados.
- **CA-9** · Dado que pulso eliminar, cuando ocurre, entonces se me pide confirmación: la
  acción es irreversible.
- **CA-10** · Dado un documento eliminado, cuando aparece citado en una conversación anterior,
  entonces la cita indica que la fuente ya no está disponible, en lugar de romper la pantalla.

## Alcance

**Incluye** · `DELETE /documentos/{id}`, orquestación del borrado en cascada (chunks y
vectores, fichero, registro), cancelación del trabajo de ingesta en curso, liberación de cuota,
diálogo de confirmación, manejo de citas huérfanas.

**No incluye** · Papelera ni restauración. Borrado masivo. Exportar antes de borrar.

## Notas técnicas

- Orden de borrado: **primero** los chunks y vectores, **después** el fichero, **por último**
  el registro. Así, si el proceso se interrumpe, lo que queda vivo es el registro, que es
  recuperable y visible; el orden inverso deja vectores sin dueño, que nadie vuelve a
  encontrar.
- Los chunks se borran por `document_id` **y** `tenant_id`, no solo por el primero: el filtro
  de tenant se aplica en todas las operaciones, también en las de escritura
  (`.claude/docs/data.md`).
- CA-5: el trabajo de ingesta comprueba que el documento sigue existiendo antes de escribir
  cada lote. Sin esa comprobación, un borrado durante el procesamiento deja chunks creados
  después del borrado — el caso que más se olvida.
- CA-8: si el borrado falla a mitad, el documento pasa a un estado que permite reintentar. No
  se deja como `listo`.
- CA-4 es el criterio que de verdad importa, y por eso su test va en integración y consulta el
  retrieval real, no las tablas.
- La cuota de documentos es de existencias (US-01-07), así que se libera sola al desaparecer
  la fila; conviene verificarlo, no asumirlo.
- Las citas de conversaciones anteriores conservan el `source_id`: la interfaz de US-05-04
  resuelve el caso de fuente no disponible.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_documentos_borrado.py` | Borrado elimina registro, fichero y chunks con sus vectores |
| Integración | `apps/api/tests/integration/test_retrieval.py` | Tras borrar, el retrieval no devuelve ningún chunk del documento |
| Integración | `apps/api/tests/integration/routers/test_documentos_borrado.py` | Borrado durante el procesamiento: no se escriben chunks posteriores |
| Integración | `apps/api/tests/integration/routers/test_documentos_borrado.py` | Fallo a mitad deja el documento marcado para reintento, nunca como disponible |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El tenant B no puede borrar un documento del A |
| Integración | `apps/api/tests/integration/test_cuotas.py` | El borrado libera cupo de documentos |
| Componente | `apps/web/src/app/(app)/documentos/borrar.test.tsx` | Pide confirmación y refleja el borrado en la lista |
| E2E | `e2e/borrado-de-documento.spec.ts` | Subir, procesar, preguntar con cita, borrar y comprobar que ya no se cita |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Verificado que el retrieval no alcanza el documento borrado
- [ ] Sin chunks escritos después de un borrado en curso
- [ ] Borrado parcial deja estado recuperable, nunca ambiguo
- [ ] Toda operación de borrado acotada por `tenant_id`
- [ ] `code-reviewer` y `database-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia borra datos de tenant
