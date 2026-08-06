# US-04-02 · Extracción de texto por formato

**Epic** E04 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-04-01 · **Bloquea a** US-04-03, US-06-03

## Historia

Como **usuario**, quiero **que el contenido de mis PDF, CSV y TXT se lea correctamente**, para
**poder preguntar sobre él y obtener respuestas fieles**.

## Contexto

Es la primera etapa real del pipeline. Su calidad limita todo lo que viene después: un PDF mal
extraído produce chunks sin sentido, embeddings ruidosos y respuestas malas, y el problema se
diagnostica cuatro etapas más tarde.

El CSV recibe un tratamiento distinto porque no es prosa: es una tabla, y además alimenta el
gráfico automático de US-06-03.

## Criterios de aceptación

- **CA-1** · Dado un PDF con texto, cuando se extrae, entonces se obtiene su contenido con el
  orden de lectura correcto y la página de origen de cada fragmento.
- **CA-2** · Dado un TXT, cuando se extrae, entonces se obtiene su contenido respetando la
  codificación, incluidos acentos y caracteres no latinos.
- **CA-3** · Dado un CSV, cuando se extrae, entonces se detectan cabeceras, tipos de columna y
  número de filas, y el contenido se representa de forma que una fila siga siendo legible como
  unidad.
- **CA-4** · Dado un CSV con separador distinto de la coma o con codificación no UTF-8, cuando
  se extrae, entonces se detecta correctamente en lugar de producir una única columna.
- **CA-5** · Dado un PDF escaneado sin capa de texto, cuando se procesa, entonces el documento
  queda en `error` con un motivo comprensible que explica que no contiene texto extraíble.
- **CA-6** · Dado un archivo corrupto o ilegible, cuando se procesa, entonces falla de forma
  controlada, sin tumbar al trabajador y sin dejar el documento en `procesando`.
- **CA-7** · Dado un documento muy grande, cuando se extrae, entonces el proceso no carga el
  fichero entero en memoria de una vez.
- **CA-8** · Dado el texto extraído, cuando se inspecciona, entonces conserva la estructura que
  después permite chunkear por límites semánticos: encabezados, párrafos y filas.
- **CA-9** · Dado un documento cuyo texto extraído está vacío, cuando se procesa, entonces se
  marca como `error` en lugar de continuar y generar cero chunks en silencio.

## Alcance

**Incluye** · Extractores por formato tras una interfaz común, detección de codificación y
separador en CSV, perfilado básico de columnas del CSV, conservación de la estructura y de la
posición de origen, manejo de errores por formato.

**No incluye** · OCR (CA-5 lo trata como error explícito, no como caso a resolver). Extracción
de imágenes o tablas embebidas en PDF como estructura. Formatos adicionales: los tres del
requisito y ninguno más.

## Notas técnicas

- `services/extraccion/` con una interfaz común y un extractor por formato, seleccionado por el
  tipo detectado en US-03-02 —el real, no la extensión declarada—.
- La posición de origen (página en PDF, línea en TXT, fila en CSV) se conserva desde aquí: es
  lo que permite que la cita de US-05-04 abra el fragmento exacto. Si se pierde en esta etapa,
  no se puede recuperar después.
- El perfilado del CSV —nombres de columna, tipo inferido, cardinalidad, nulos— se guarda como
  metadato del documento porque US-06-03 lo necesita para proponer un gráfico sin volver a leer
  el fichero.
- Las bibliotecas de extracción son síncronas y pesadas: van en `run_in_threadpool` o en el
  proceso trabajador, nunca bloqueando el bucle de eventos (`.claude/docs/backend.md`).
- CA-7 con lectura por streaming o por páginas. Un PDF grande cargado entero en memoria en un
  trabajador con varios documentos en vuelo es un fallo por memoria agotada.
- Antes de escribir un extractor propio, buscar una implementación existente
  (`.claude/docs/quality.md`): extraer texto de PDF está resuelto y hacerlo a mano es un mal
  uso del tiempo.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_extraccion_pdf.py` | Orden de lectura y página de origen de cada fragmento |
| Unitario | `apps/api/tests/unit/services/test_extraccion_pdf.py` | PDF sin capa de texto → error explícito, no cero chunks |
| Unitario | `apps/api/tests/unit/services/test_extraccion_txt.py` | Codificaciones distintas, con acentos y caracteres no latinos |
| Unitario | `apps/api/tests/unit/services/test_extraccion_csv.py` | Separadores y codificaciones alternativas se detectan |
| Unitario | `apps/api/tests/unit/services/test_extraccion_csv.py` | Perfilado: nombres, tipos, nulos y cardinalidad de columnas |
| Unitario | `apps/api/tests/unit/services/test_extraccion.py` | Archivo corrupto → fallo controlado, sin tumbar el trabajador |
| Integración | `apps/api/tests/integration/test_ingesta.py` | Un documento de cada formato recorre la etapa completa |

Los ficheros de ejemplo viven junto a los tests, versionados y pequeños.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Un fichero de ejemplo por formato y por caso límite, versionado
- [ ] La posición de origen se conserva para poder citar después
- [ ] Sin carga completa en memoria de documentos grandes
- [ ] Extracción fuera del bucle de eventos
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia procesa contenido de ficheros de usuario
