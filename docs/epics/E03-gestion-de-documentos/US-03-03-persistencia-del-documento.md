# US-03-03 · Persistencia del archivo y registro del documento

**Epic** E03 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-01-05, US-01-07 · **Bloquea a** US-03-01, US-03-04, US-03-05, US-04-01

## Historia

Como **usuario**, quiero **que mi archivo quede guardado y registrado a mi nombre en cuanto
termina de subir**, para **poder verlo en mi lista y que empiece a procesarse**.

## Criterios de aceptación

- **CA-1** · Dado un archivo válido y cuota disponible, cuando termina la subida, entonces se
  almacena el fichero y se crea el registro del documento con `tenant_id`, nombre original,
  tamaño, tipo, hash del contenido y estado inicial.
- **CA-2** · Dado el documento creado, cuando se confirma, entonces se encola su ingesta y la
  respuesta incluye el identificador con el que consultar su estado.
- **CA-3** · Dado un tenant que ha alcanzado su tope de documentos, cuando intenta subir uno
  más, entonces recibe `429` y **no** se almacena el fichero ni se crea el registro.
- **CA-4** · Dado que el registro en base de datos falla después de almacenar el fichero,
  cuando ocurre, entonces el fichero se elimina del almacenamiento y no queda huérfano.
- **CA-5** · Dado que el almacenamiento falla, cuando ocurre, entonces no se crea registro y el
  usuario recibe un error accionable, no un `500` con detalle interno.
- **CA-6** · Dado un archivo idéntico a uno ya subido por el mismo tenant, cuando se procesa,
  entonces se aplica la política definida —rechazar o reutilizar— y en ningún caso se duplica
  el contenido almacenado.
- **CA-7** · Dado un documento del tenant A, cuando el tenant B pide su identificador, entonces
  recibe 403 o 404, nunca el documento.
- **CA-8** · Dada la ruta de almacenamiento, cuando la inspecciono, entonces incluye el
  `tenant_id` y un identificador generado por el servidor, nunca el nombre subido por el
  usuario.
- **CA-9** · Dada la comprobación de cuota, cuando ocurre, entonces sucede **antes** de
  transferir y almacenar, no después.

## Alcance

**Incluye** · `POST /documentos`, tabla `documents` con su migración, servicio de
almacenamiento con una interfaz que abstrae el destino, cálculo del hash, comprobación de
cuota, encolado de la ingesta, limpieza ante fallo parcial, `GET /documentos` paginado.

**No incluye** · La ejecución de la ingesta (E04). El borrado (US-03-05). Descarga del fichero
original. Versionado.

## Notas técnicas

- Tabla `documents` con `id`, `tenant_id` FK, `nombre_original`, `ruta_almacenamiento`,
  `tipo_mime`, `tamano_bytes`, `hash_contenido`, `estado`, `error_mensaje`, `creado_en`,
  `actualizado_en`. `UNIQUE (tenant_id, hash_contenido)` si la política de CA-6 es reutilizar;
  índice que empieza por `tenant_id` (`.claude/docs/data.md`).
- Estados: `subiendo` → `procesando` → `listo`, con `error` como estado terminal alternativo.
  Este enum es el contrato que consumen US-03-04 y E04; se define aquí y no se amplía sin
  actualizar ambos.
- Orden de operaciones: comprobar cuota → almacenar fichero → crear registro → encolar. Si el
  registro falla, se borra el fichero (CA-4). El orden inverso deja registros apuntando a
  ficheros que no existen, que es peor de diagnosticar.
- El hash del contenido es lo que hace idempotente la ingesta de E04
  (`.claude/docs/rag.md`): reprocesar el mismo documento no debe duplicar chunks.
- Almacenamiento tras una interfaz en `services/almacenamiento.py`. En desarrollo, volumen
  local del compose; la interfaz permite cambiar a un objeto en la nube sin tocar el servicio
  de documentos.
- Lectura y escritura de ficheros de forma asíncrona o en `run_in_threadpool`: la lectura
  bloqueante está prohibida desde una ruta async (`.claude/docs/backend.md`).
- `GET /documentos` con `LIMIT` y paginación por keyset.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_documentos.py` | Subida válida crea fichero y registro y encola la ingesta |
| Integración | `apps/api/tests/integration/routers/test_documentos.py` | Cuota agotada → 429 sin almacenar ni registrar |
| Integración | `apps/api/tests/integration/routers/test_documentos.py` | Fallo del registro tras almacenar → el fichero se elimina |
| Integración | `apps/api/tests/integration/routers/test_documentos.py` | Fallo del almacenamiento → error accionable, sin registro |
| Integración | `apps/api/tests/integration/routers/test_documentos.py` | Archivo duplicado sigue la política definida, sin duplicar contenido |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El tenant B no puede leer ni listar documentos del A |
| Unitario | `apps/api/tests/unit/services/test_almacenamiento.py` | La ruta incluye `tenant_id` e identificador generado, nunca el nombre del usuario |
| Integración | `apps/api/tests/integration/test_migrations.py` | La migración de `documents` sube y baja sobre datos realistas |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Sin ficheros huérfanos ni registros sin fichero ante fallo parcial
- [ ] Cuota comprobada antes de consumir almacenamiento
- [ ] Toda query filtra por `tenant_id`; el listado lleva `LIMIT`
- [ ] Enum de estados documentado y compartido con E04
- [ ] `code-reviewer` y `database-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia almacena ficheros de usuario
