# US-03-02 · Validación de formato y tamaño

**Epic** E03 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-03-01 · **Bloquea a** —

## Historia

Como **usuario**, quiero **que se me avise en el momento si mi archivo es demasiado grande o
de un tipo que no se admite**, para **no esperar a que suba entero para descubrirlo**.

## Contexto

El requisito pide alerta **inmediata**. Eso implica validar en el cliente antes de empezar a
transferir. Pero la validación de cliente es comodidad, no seguridad: cualquiera puede saltarse
el formulario, así que el servidor valida otra vez y es el que decide. Las dos comprobaciones
son necesarias y ninguna sustituye a la otra.

## Criterios de aceptación

- **CA-1** · Dado un archivo que excede el tamaño máximo, cuando lo suelto en la zona, entonces
  veo el error **antes** de que empiece a transferirse, indicando el tamaño del archivo y el
  máximo permitido.
- **CA-2** · Dado un archivo con extensión no admitida, cuando lo suelto, entonces veo el error
  al instante, indicando qué formatos se aceptan.
- **CA-3** · Dado que subo varios archivos y solo algunos son válidos, cuando se procesan,
  entonces los válidos suben y los inválidos se señalan uno a uno con su motivo.
- **CA-4** · Dado un archivo que pasa la validación del cliente pero se envía manipulado,
  cuando llega al servidor, entonces se rechaza con `422` y no se almacena nada.
- **CA-5** · Dado un archivo con extensión `.pdf` cuyo contenido real no es un PDF, cuando llega
  al servidor, entonces se rechaza: la validación mira el contenido, no solo la extensión.
- **CA-6** · Dado un archivo con un nombre que incluye rutas o caracteres de control, cuando se
  procesa, entonces el nombre se normaliza y nunca se usa tal cual para construir una ruta de
  escritura.
- **CA-7** · Dado un archivo vacío, cuando lo subo, entonces se rechaza con un motivo claro.
- **CA-8** · Dado un error de validación, cuando lo leo, entonces el mensaje es accionable y no
  filtra rutas internas, nombres de bucket ni detalles del servidor.
- **CA-9** · Dado un lector de pantalla, cuando aparece un error de validación, entonces se
  anuncia y queda asociado al archivo que lo provocó.

## Alcance

**Incluye** · Límites de tamaño y lista de formatos en configuración compartida, validación en
cliente antes de transferir, validación en servidor por contenido, normalización del nombre,
mensajes de error accionables, límite de tamaño también en la capa del servidor HTTP.

**No incluye** · Análisis antivirus. Extracción del contenido (US-04-02). Conversión de
formatos.

## Notas técnicas

- Formatos admitidos: PDF, CSV y TXT, según el requisito. El tamaño máximo y la lista viven en
  configuración (US-00-02) y se exponen al cliente por un endpoint o una variable pública, para
  que cliente y servidor no puedan desincronizarse — dos constantes copiadas siempre acaban
  divergiendo.
- CA-5 se comprueba leyendo los primeros bytes del fichero y contrastando la firma con el tipo
  declarado. La extensión y el `Content-Type` los controla el cliente y no son fiables.
- CA-6: el nombre original se guarda como metadato para mostrarlo, pero la ruta de
  almacenamiento se construye con un identificador generado por el servidor. Un nombre de
  archivo nunca entra en una ruta de escritura.
- El límite de tamaño se aplica también en la capa del servidor HTTP, no solo en el handler:
  si no, una subida enorme se transfiere entera antes de ser rechazada.
- Validación por constraints de Pydantic antes que validación escrita a mano
  (`.claude/docs/backend.md`).

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_validacion_documento.py` | Firma de contenido que no coincide con la extensión → rechazo |
| Unitario | `apps/api/tests/unit/services/test_validacion_documento.py` | Nombres con rutas o caracteres de control se normalizan |
| Unitario | `apps/api/tests/unit/services/test_validacion_documento.py` | Archivo vacío y archivo por encima del máximo → rechazo con motivo |
| Integración | `apps/api/tests/integration/routers/test_documentos_subida.py` | Petición manipulada que salta el cliente → 422 y nada almacenado |
| Integración | `apps/api/tests/integration/routers/test_documentos_subida.py` | El mensaje de error no filtra rutas ni nombres de bucket |
| Componente | `apps/web/src/app/(app)/documentos/validacion.test.tsx` | Error mostrado antes de transferir, con tamaño y máximo |
| Componente | `apps/web/src/app/(app)/documentos/validacion.test.tsx` | Lote mixto: válidos suben, inválidos se señalan individualmente |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Validación en cliente **y** en servidor, con una sola fuente de configuración
- [ ] Validación por contenido, no solo por extensión
- [ ] Nombres de archivo normalizados y nunca usados en rutas de escritura
- [ ] Mensajes de error sin filtrar detalles internos
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia valida ficheros de usuario
