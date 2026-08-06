# US-06-01 · Dashboard de uso con KPIs

**Epic** E06 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-06-02, US-02-01 · **Bloquea a** —

## Historia

Como **usuario**, quiero **ver de un vistazo cuánto he usado la plataforma este mes**, para
**saber en qué punto estoy respecto a mis límites y qué está pasando con mis datos**.

## Contexto

Es la pantalla principal del producto y la primera que se ve al entrar. `.claude/docs/dataviz.md`
fija cómo se elige la forma de cada gráfico y qué estados debe implementar; US-02-01 fija los
colores. Esta historia los aplica.

## Criterios de aceptación

- **CA-1** · Dado que entro en la aplicación, cuando se carga la pantalla principal, entonces
  veo KPIs con las consultas realizadas este mes, el almacenamiento consumido y el número de
  documentos.
- **CA-2** · Dado un KPI, cuando lo miro, entonces incluye su valor actual, su variación
  respecto al periodo anterior y su unidad.
- **CA-3** · Dada la evolución del uso, cuando la miro, entonces veo un gráfico temporal de
  consultas por día del mes en curso.
- **CA-4** · Dado un gráfico de barras, cuando se dibuja, entonces su eje Y empieza en cero.
- **CA-5** · Dadas las fechas del eje X, cuando se muestran, entonces tienen formato legible, no
  marcas de tiempo crudas.
- **CA-6** · Dado un gráfico, cuando implemento sus estados, entonces cubre cargando, vacío,
  error y parcial, según el contrato de US-06-05.
- **CA-7** · Dado un usuario nuevo sin actividad, cuando entra, entonces ve un estado vacío que
  explica qué hacer, no gráficos a cero que parecen un error.
- **CA-8** · Dado que cambio el rango de fechas, cuando lo hago, entonces el rango queda
  reflejado en la URL y puedo compartir el enlace con ese filtro aplicado.
- **CA-9** · Dado el dashboard del tenant A, cuando se calculan sus métricas, entonces ningún
  número incluye actividad del tenant B.
- **CA-10** · Dado un móvil, cuando abro el dashboard, entonces los KPIs y gráficos se apilan y
  siguen siendo legibles.
- **CA-11** · Dado un lector de pantalla, cuando llega a un gráfico, entonces dispone de una
  alternativa en tabla con los mismos datos.
- **CA-12** · Dada la página cargada, cuando mido el JavaScript, entonces se mantiene por debajo
  de 300 kB gzip pese a incluir gráficos.

## Alcance

**Incluye** · Pantalla principal, tarjetas de KPI con Tremor, gráfico temporal con Recharts,
selector de rango de fechas persistido en la URL, alternativa en tabla, estados del gráfico,
disposición responsiva.

**No incluye** · Los agregados y su endpoint (US-06-02). El gráfico derivado de un CSV
(US-06-03). Personalizar qué KPIs se ven. Exportar el dashboard.

## Notas técnicas

- Antes de escribir la primera línea de gráfico, leer la skill `dataviz` y
  `.claude/docs/dataviz.md`: la elección de forma sale de la pregunta que responde el gráfico,
  no del gusto.
- Tremor para las tarjetas de KPI, Recharts para el gráfico temporal. No se mezclan ambos para
  el mismo tipo de gráfico en la misma vista (`.claude/docs/dataviz.md`).
- Los colores salen de las custom properties de US-02-01. Ningún `fill` hexadecimal ni
  `color="blue"` de Tremor.
- CA-8 aplica la regla de estado en la URL de `.claude/docs/frontend.md`: en un producto de
  analítica, un dashboard filtrado tiene que poder compartirse por enlace. El rango va en search
  params, no en estado local.
- Los gráficos se importan con `dynamic()`: las librerías son pesadas y no deben entrar en el
  bundle inicial (CA-12).
- La página es Server Component que hace `await` del endpoint de agregados; solo el selector de
  rango y el gráfico interactivo son cliente.
- CA-4 no es cosmético: truncar el eje Y de un gráfico de barras exagera diferencias y es
  engañoso.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/dashboard/kpi.test.tsx` | Valor, variación y unidad; variación negativa y sin datos previos |
| Componente | `apps/web/src/app/(app)/dashboard/grafico-uso.test.tsx` | Eje Y desde cero; fechas legibles en el eje X |
| Componente | `apps/web/src/app/(app)/dashboard/grafico-uso.test.tsx` | Los cuatro estados del contrato de US-06-05 |
| Componente | `apps/web/src/app/(app)/dashboard/grafico-uso.test.tsx` | Alternativa en tabla disponible para lectores de pantalla |
| Componente | `apps/web/src/app/(app)/dashboard/pagina.test.tsx` | Usuario sin actividad → estado vacío explicativo |
| Unitario | `apps/web/src/app/(app)/dashboard/use-rango.test.ts` | El rango de fechas se lee y se escribe en la URL |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Las métricas del tenant A no incluyen actividad del B |
| E2E | `e2e/dashboard.spec.ts` | Carga del dashboard con datos reales (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Ningún color definido fuera de los tokens de US-02-01
- [ ] Los cuatro estados implementados en cada gráfico
- [ ] Rango de fechas compartible por enlace
- [ ] Alternativa en tabla para lectores de pantalla
- [ ] Presupuesto de <300 kB JS gzip respetado, con gráficos importados dinámicamente
- [ ] `code-reviewer` y `react-reviewer` ejecutados
