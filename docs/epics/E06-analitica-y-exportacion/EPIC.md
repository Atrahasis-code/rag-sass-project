# E06 · Analítica y exportación

**Estado** Pendiente · **Historias** 5 · **Depende de** E05

## Objetivo

Que el usuario vea de un vistazo cómo está usando la plataforma, obtenga un gráfico útil de un
CSV sin configurar nada, y pueda llevarse una respuesta larga fuera de la aplicación.

## Requisitos de usuario cubiertos

- **Visualización de métricas** — gráficos de resumen de uso en la pantalla principal: total de
  consultas del mes, espacio de almacenamiento consumido.
- **Análisis de datos (CSV)** — si el usuario sube un CSV con datos estructurados, poder ver un
  gráfico básico generado automáticamente a partir de las columnas principales.
- **Exportación de resultados** — exportar las respuestas largas o los resúmenes generados por
  el chat en un formato portátil (PDF o Markdown).

Cierra además el requisito no funcional de retroalimentación visual en su parte de gráficos,
mediante US-06-05.

## Alcance

**Incluye**

- Dashboard con KPIs de uso y su evolución
- Agregados precalculados en el servidor
- Perfilado de un CSV y gráfico sugerido automáticamente
- Exportación de una respuesta o una conversación a Markdown y a PDF
- Contrato de estados obligatorios de todo gráfico del producto

**No incluye**

- Constructor de gráficos configurable por el usuario. El requisito pide un gráfico **básico y
  automático**; un constructor es otro producto
- Cuadros de mando personalizables o widgets reordenables
- Exportación programada o envío por correo
- Analítica de negocio agregada entre tenants

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-06-01](US-06-01-dashboard-de-uso.md) | Dashboard de uso con KPIs | Must | M | US-06-02, US-02-01 |
| [US-06-02](US-06-02-agregados-precalculados.md) | Agregados de uso precalculados | Must | M | US-05-07 |
| [US-06-03](US-06-03-perfilado-de-csv.md) | Perfilado de CSV y gráfico automático | Should | L | US-04-02, US-06-05 |
| [US-06-04](US-06-04-exportacion-md-y-pdf.md) | Exportación a Markdown y PDF | Should | M | US-05-05 |
| [US-06-05](US-06-05-estados-de-grafico.md) | Contrato de estados de gráfico | Must | S | US-02-04 |

US-06-05 es pequeña pero bloquea a las demás: define el envoltorio que todo gráfico usa.

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | Todas las métricas y agregados se calculan y consultan por `tenant_id`; ningún número mezcla tenants |
| 2 · Citas siempre | US-06-04: lo exportado conserva las citas de la respuesta original, con su documento de origen |
| 4 · Sobre de respuesta uniforme | Los endpoints de métricas devuelven el sobre con su `meta` |

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Agregar en cada carga de página | El dashboard se degrada según crecen los datos, que es justo cuando más se mira | US-06-02 precalcula; `.claude/docs/data.md` lo exige para un producto de analítica |
| Mandar todos los puntos al navegador | Página pesada para dibujar unos cientos de píxeles | Agregación en servidor (`.claude/docs/dataviz.md`) |
| Un CSV con columnas ambiguas produce un gráfico sin sentido | Peor que no ofrecer gráfico: da una impresión falsa de análisis | US-06-03 exige umbral de confianza y estado "no se pudo sugerir" |
| Librerías de gráficos en el bundle inicial | Se rompe el presupuesto de <300 kB JS gzip | Importación con `dynamic()`, verificada |

## Módulos de referencia

- `.claude/docs/dataviz.md` — sistema de color, elección de forma, ejes, estados obligatorios
- Skill `dataviz` (built-in) — método general antes de escribir la primera línea de gráfico
- `.claude/docs/data.md` — agregados precalculados, particionado, retención
- `.claude/docs/frontend.md` — estado en la URL, importación dinámica, rendimiento

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] E2E de carga del dashboard en verde (flujo crítico de `.claude/docs/quality.md`)
- [ ] Todo gráfico del producto implementa los cuatro estados obligatorios
- [ ] Ningún gráfico define colores propios: todos usan la paleta de US-02-01
- [ ] Presupuesto de <300 kB JS gzip respetado con los gráficos incluidos
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer`, `react-reviewer` y `database-reviewer` ejecutados
