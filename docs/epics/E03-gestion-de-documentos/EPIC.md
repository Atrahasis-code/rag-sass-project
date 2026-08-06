# E03 · Gestión de documentos

**Estado** Pendiente · **Historias** 5 · **Depende de** E01, E02

## Objetivo

Que un usuario pueda subir documentos arrastrándolos, ver en qué estado está cada uno mientras
se procesan y borrarlos sabiendo que no queda ningún rastro suyo en la plataforma.

## Requisitos de usuario cubiertos

- **Carga de archivos** — subir PDF, CSV y TXT mediante arrastrar y soltar.
- **Validación de subida** — alerta inmediata si el archivo excede el tamaño máximo o el
  formato no es compatible.
- **Estado de procesamiento** — tabla de documentos con indicador de estado en tiempo real:
  subiendo, procesando, listo, error.
- **Gestión de archivos** — eliminar cualquier documento, borrando los datos tanto del
  almacenamiento como de la base de datos vectorial.

## Alcance

**Incluye**

- Zona de arrastrar y soltar con selector de archivo alternativo
- Validación de formato y tamaño en cliente y servidor
- Almacenamiento del fichero y registro del documento, contra la cuota del plan
- Tabla de documentos con estado que se actualiza solo
- Borrado permanente en cascada

**No incluye**

- El procesamiento en sí: extracción, chunking, embeddings e indexado son E04. Este epic
  define el contrato de estados y encola el trabajo; E04 lo ejecuta.
- Carpetas, etiquetas o búsqueda de documentos
- Vista previa del contenido del documento
- Compartir documentos entre cuentas
- Versionado: volver a subir un archivo con el mismo nombre crea un documento nuevo

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-03-01](US-03-01-subida-drag-and-drop.md) | Subida por arrastrar y soltar | Must | M | US-02-03, US-03-03 |
| [US-03-02](US-03-02-validacion-de-archivo.md) | Validación de formato y tamaño | Must | M | US-03-01 |
| [US-03-03](US-03-03-persistencia-del-documento.md) | Persistencia del archivo y registro del documento | Must | M | US-01-05, US-01-07 |
| [US-03-04](US-03-04-tabla-con-estado-en-tiempo-real.md) | Tabla de documentos con estado en tiempo real | Must | M | US-03-03, US-02-04 |
| [US-03-05](US-03-05-eliminacion-en-cascada.md) | Eliminación permanente en cascada | Must | M | US-03-03 |

US-03-01 depende de US-03-03 porque la interfaz necesita un endpoint contra el que subir. En
la práctica se implementa el backend primero y la interfaz después, dentro del mismo epic.

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | Todo documento nace con `tenant_id`; listar, descargar y borrar están acotados por él, con test de fuga por endpoint |
| 4 · Sobre de respuesta uniforme | Los errores de validación y de cuota (`422`, `429`) usan el sobre de US-00-04 |
| 5 · Secretos solo por entorno | Las credenciales del almacenamiento se validan al arranque y nunca llegan al cliente |

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Un fichero subido queda huérfano si falla el registro en base de datos | Almacenamiento que crece sin dueño y cuota que miente | US-03-03 define el orden de operaciones y la limpieza ante fallo parcial |
| El borrado deja vectores vivos | El asistente sigue citando un documento que el usuario cree eliminado — fallo de confianza y de privacidad | US-03-05 lo trata como criterio principal, con test que verifica que el retrieval ya no lo alcanza |
| Un fichero malicioso o con nombre manipulado | Escritura fuera de ruta, contenido ejecutable | US-03-02 valida por contenido y no solo por extensión, y normaliza el nombre |
| Consultar el estado por sondeo agresivo | Carga innecesaria sobre la API | US-03-04 fija la estrategia de actualización y su intervalo |

## Módulos de referencia

- `.claude/docs/backend.md` — subida, dependencias, errores, async
- `.claude/docs/data.md` — tenancy, índices, migraciones
- `.claude/docs/rag.md` — contrato de ingesta que este epic alimenta
- `.claude/docs/frontend.md` — estado del servidor, TanStack Query, listas
- `.claude/docs/quality.md` — disparadores de revisión de seguridad (subida de ficheros)

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] E2E de ingesta de documento en verde (flujo crítico de `.claude/docs/quality.md`)
- [ ] Test de fuga por cada endpoint del epic
- [ ] Un documento borrado no es alcanzable ni por listado, ni por almacenamiento, ni por
      retrieval
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — el epic procesa ficheros de usuario
