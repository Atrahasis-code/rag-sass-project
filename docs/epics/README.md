# Epics e historias de usuario

Descomposición del producto en unidades implementables. Cada epic es una capacidad completa;
cada historia es una unidad que se puede abrir en RED, implementar y cerrar sin arrastrar
decisiones de otras.

## Cómo se usa

1. Se trabaja en el orden de los epics. El número **es** el orden: E00 antes que E01, y así.
2. Dentro de un epic, se respeta el campo *Bloqueada por* de cada historia.
3. Antes de implementar una historia se leen los módulos de `.claude/docs/` que lista su
   epic. Son rutas planas: se abren con `Read`, no están precargadas.
4. Flujo por historia: `tdd-guide` (test que falla) → implementación → `code-reviewer` →
   `security-reviewer` si toca auth, datos de tenant, ficheros o cuotas → commit convencional.
5. Rama y commit referencian el ID: `feat: US-03-01 subida por arrastrar y soltar`.

Los criterios de aceptación **no redefinen** reglas del proyecto. Cuando un criterio depende
de un valor fijado (umbral de retrieval, tamaño de chunk, umbral de cobertura, forma del
sobre de respuesta), cita el módulo de `.claude/docs/` donde vive. Una sola fuente de verdad.

Plantillas para añadir epics o historias nuevas: [`_plantillas/`](_plantillas/).

## Estado

| # | Epic | Historias | Depende de | Estado |
|---|---|---|---|---|
| E00 | [Fundaciones](E00-fundaciones/EPIC.md) | 5 | — | En curso · US-00-01 a US-00-04 hechas |
| E01 | [Autenticación y plan](E01-autenticacion-y-plan/EPIC.md) | 7 | E00 | Pendiente |
| E02 | [Sistema de diseño y shell](E02-sistema-de-diseno/EPIC.md) | 5 | E00 | Pendiente |
| E03 | [Gestión de documentos](E03-gestion-de-documentos/EPIC.md) | 5 | E01, E02 | Pendiente |
| E04 | [Ingesta y RAG](E04-ingesta-y-rag/EPIC.md) | 6 | E03 | Pendiente |
| E05 | [Asistente de chat](E05-asistente-de-chat/EPIC.md) | 7 | E04 | Pendiente |
| E06 | [Analítica y exportación](E06-analitica-y-exportacion/EPIC.md) | 5 | E05 | Pendiente |

**40 historias.** E02 puede avanzar en paralelo a E01: no comparten superficie.

## Por qué este orden

E00 existe porque hoy el repositorio no tiene código. Sin entorno reproducible, esquema
multi-tenant y sobre de respuesta uniforme, la primera historia de producto tendría que
inventarse las tres cosas a la vez y las decisiones quedarían enterradas en un commit de
funcionalidad.

E02 va antes que cualquier UI de producto. Si documentos, chat y dashboard se construyen
primero, cada uno inventa sus propios tokens de color y espaciado, y el requisito de modo
oscuro se convierte en una auditoría de toda la aplicación en vez de un conmutador.

E04 está separado de E05 porque el pipeline de ingesta y retrieval se puede evaluar solo
—recall@k y MRR contra un conjunto dorado— sin que exista interfaz de chat. Mezclarlos
significa depurar calidad de retrieval a través de una UI de streaming, que es la peor forma
posible de hacerlo.

## Trazabilidad de requisitos

Cada requisito del enunciado original y las historias que lo cubren.

### Módulo de autenticación y perfil

| Requisito | Historias |
|---|---|
| Registro y acceso (correo/contraseña u OAuth) | US-01-01, US-01-02, US-01-03 |
| Gestión de sesión (JWT con expiración por inactividad) | US-01-04 |
| Control de suscripción (plan y límites visibles) | US-01-06, US-01-07 |

### Módulo de gestión de documentos

| Requisito | Historias |
|---|---|
| Carga de archivos por arrastrar y soltar | US-03-01 |
| Validación de subida (tamaño y formato) | US-03-02 |
| Estado de procesamiento en tiempo real | US-03-04, US-04-01 |
| Gestión de archivos (borrado permanente) | US-03-05 |

### Módulo del asistente de IA

| Requisito | Historias |
|---|---|
| Interfaz de conversación fluida | US-05-01, US-05-03 |
| Consultas contextuales sin alucinación | US-04-05, US-05-02 |
| Transparencia de fuentes (citas) | US-04-03, US-05-04 |
| Historial de chat | US-05-05 |

### Módulo de analítica y dashboard

| Requisito | Historias |
|---|---|
| Visualización de métricas de uso | US-06-01, US-06-02 |
| Análisis automático de CSV | US-06-03 |
| Exportación de resultados (PDF o Markdown) | US-06-04 |

### Requisitos no funcionales

| Requisito | Historias |
|---|---|
| Diseño responsivo | US-02-03 |
| Retroalimentación visual (skeletons, spinners) | US-02-04, US-06-05 |
| Modo oscuro/claro | US-02-01, US-02-02 |

## Índice de historias

### E00 · Fundaciones

| ID | Historia |
|---|---|
| US-00-01 | [Entorno reproducible con Docker Compose](E00-fundaciones/US-00-01-entorno-reproducible.md) |
| US-00-02 | [Configuración y secretos validados al arranque](E00-fundaciones/US-00-02-configuracion-y-secretos.md) |
| US-00-03 | [Esquema base multi-tenant y migración inicial](E00-fundaciones/US-00-03-esquema-base-y-migracion-inicial.md) |
| US-00-04 | [Sobre de respuesta uniforme y manejo central de errores](E00-fundaciones/US-00-04-sobre-de-respuesta-y-errores.md) |
| US-00-05 | [Arnés de tests y cobertura](E00-fundaciones/US-00-05-arnes-de-tests.md) |

### E01 · Autenticación y plan

| ID | Historia |
|---|---|
| US-01-01 | [Registro con correo y contraseña](E01-autenticacion-y-plan/US-01-01-registro-con-correo.md) |
| US-01-02 | [Inicio de sesión y emisión de JWT](E01-autenticacion-y-plan/US-01-02-inicio-de-sesion-jwt.md) |
| US-01-03 | [Acceso con proveedor OAuth](E01-autenticacion-y-plan/US-01-03-acceso-con-oauth.md) |
| US-01-04 | [Expiración de sesión por inactividad](E01-autenticacion-y-plan/US-01-04-expiracion-de-sesion.md) |
| US-01-05 | [Resolución de tenant y aislamiento](E01-autenticacion-y-plan/US-01-05-resolucion-de-tenant.md) |
| US-01-06 | [Perfil con plan y límites de la cuenta](E01-autenticacion-y-plan/US-01-06-perfil-plan-y-limites.md) |
| US-01-07 | [Aplicación de cuotas](E01-autenticacion-y-plan/US-01-07-aplicacion-de-cuotas.md) |

### E02 · Sistema de diseño y shell

| ID | Historia |
|---|---|
| US-02-01 | [Tokens de tema y paleta única de gráficos](E02-sistema-de-diseno/US-02-01-tokens-y-paleta.md) |
| US-02-02 | [Cambio de tema claro/oscuro sin parpadeo](E02-sistema-de-diseno/US-02-02-tema-claro-oscuro.md) |
| US-02-03 | [Shell de aplicación responsivo](E02-sistema-de-diseno/US-02-03-shell-responsivo.md) |
| US-02-04 | [Estados de carga reutilizables](E02-sistema-de-diseno/US-02-04-estados-de-carga.md) |
| US-02-05 | [Base de accesibilidad](E02-sistema-de-diseno/US-02-05-base-de-accesibilidad.md) |

### E03 · Gestión de documentos

| ID | Historia |
|---|---|
| US-03-01 | [Subida por arrastrar y soltar](E03-gestion-de-documentos/US-03-01-subida-drag-and-drop.md) |
| US-03-02 | [Validación de formato y tamaño](E03-gestion-de-documentos/US-03-02-validacion-de-archivo.md) |
| US-03-03 | [Persistencia del archivo y registro del documento](E03-gestion-de-documentos/US-03-03-persistencia-del-documento.md) |
| US-03-04 | [Tabla de documentos con estado en tiempo real](E03-gestion-de-documentos/US-03-04-tabla-con-estado-en-tiempo-real.md) |
| US-03-05 | [Eliminación permanente en cascada](E03-gestion-de-documentos/US-03-05-eliminacion-en-cascada.md) |

### E04 · Ingesta y RAG

| ID | Historia |
|---|---|
| US-04-01 | [Cola de ingesta en segundo plano](E04-ingesta-y-rag/US-04-01-cola-de-ingesta.md) |
| US-04-02 | [Extracción de texto por formato](E04-ingesta-y-rag/US-04-02-extraccion-de-texto.md) |
| US-04-03 | [Chunking semántico con metadatos de cita](E04-ingesta-y-rag/US-04-03-chunking-con-metadatos.md) |
| US-04-04 | [Embeddings idempotentes con reintentos](E04-ingesta-y-rag/US-04-04-embeddings-idempotentes.md) |
| US-04-05 | [Retrieval filtrado por tenant con umbral](E04-ingesta-y-rag/US-04-05-retrieval-con-umbral.md) |
| US-04-06 | [Arnés de evaluación del retrieval](E04-ingesta-y-rag/US-04-06-arnes-de-evaluacion.md) |

### E05 · Asistente de chat

| ID | Historia |
|---|---|
| US-05-01 | [Endpoint de chat con streaming SSE](E05-asistente-de-chat/US-05-01-endpoint-sse.md) |
| US-05-02 | [Respuesta anclada al contexto](E05-asistente-de-chat/US-05-02-respuesta-anclada.md) |
| US-05-03 | [Interfaz de conversación](E05-asistente-de-chat/US-05-03-interfaz-de-conversacion.md) |
| US-05-04 | [Citas clicables con fragmento de origen](E05-asistente-de-chat/US-05-04-citas-clicables.md) |
| US-05-05 | [Historial de conversaciones](E05-asistente-de-chat/US-05-05-historial-de-conversaciones.md) |
| US-05-06 | [Cancelación y error a mitad del stream](E05-asistente-de-chat/US-05-06-cancelacion-y-error-en-stream.md) |
| US-05-07 | [Límite de peticiones y presupuesto de tokens](E05-asistente-de-chat/US-05-07-limite-de-peticiones.md) |

### E06 · Analítica y exportación

| ID | Historia |
|---|---|
| US-06-01 | [Dashboard de uso con KPIs](E06-analitica-y-exportacion/US-06-01-dashboard-de-uso.md) |
| US-06-02 | [Agregados de uso precalculados](E06-analitica-y-exportacion/US-06-02-agregados-precalculados.md) |
| US-06-03 | [Perfilado de CSV y gráfico automático](E06-analitica-y-exportacion/US-06-03-perfilado-de-csv.md) |
| US-06-04 | [Exportación a Markdown y PDF](E06-analitica-y-exportacion/US-06-04-exportacion-md-y-pdf.md) |
| US-06-05 | [Contrato de estados de gráfico](E06-analitica-y-exportacion/US-06-05-estados-de-grafico.md) |

## Convenciones

- Epic: `E<NN>-<slug>/EPIC.md`. Historia: `US-<NN>-<MM>-<slug>.md`, hermana de su `EPIC.md`.
- Los IDs son **inmutables**: se referencian desde ramas, commits y otras historias. Una
  historia que deja de tener sentido se marca como descartada, no se renumera.
- Prioridad en MoSCoW (Must / Should / Could). Talla en S / M / L, relativa, no en horas.
- Historia nueva: se añade al final de su epic con el siguiente `MM` libre, se registra en la
  tabla del `EPIC.md` y en el índice de este archivo.
