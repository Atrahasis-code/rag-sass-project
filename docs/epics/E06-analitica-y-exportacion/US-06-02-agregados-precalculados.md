# US-06-02 · Agregados de uso precalculados

**Epic** E06 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-07 · **Bloquea a** US-06-01

## Historia

Como **usuario**, quiero **que la pantalla principal cargue rápido aunque lleve meses usando la
plataforma**, para **no esperar cada vez que entro**.

## Contexto

`.claude/docs/data.md` lo pide explícitamente por ser un producto de analítica: precalcular
agregados de dashboards en vistas materializadas o tablas de rollup, en vez de agregar en cada
carga de página. Y `.claude/docs/dataviz.md` insiste por el otro extremo: agregar en el
servidor, no mandar cien mil puntos al navegador para dibujar cuatrocientos píxeles.

El consumo por petición ya se registra desde US-05-07. Esta historia lo convierte en algo
consultable en tiempo constante.

## Criterios de aceptación

- **CA-1** · Dado el endpoint de métricas, cuando se llama, entonces devuelve consultas del mes,
  almacenamiento consumido, número de documentos y la serie diaria de consultas.
- **CA-2** · Dada la consulta de agregados, cuando se ejecuta, entonces lee de tablas de rollup
  o vistas materializadas, sin recorrer la tabla de eventos completa.
- **CA-3** · Dado un tenant con actividad de varios meses, cuando carga el dashboard, entonces
  el tiempo de respuesta no crece de forma apreciable con el histórico.
- **CA-4** · Dada una actividad recién ocurrida, cuando consulto las métricas, entonces se
  refleja dentro del margen de frescura documentado.
- **CA-5** · Dado el margen de frescura, cuando el dashboard muestra los datos, entonces indica
  a qué momento corresponden.
- **CA-6** · Dado el cálculo de agregados, cuando se ejecuta, entonces está acotado por
  `tenant_id` y ninguna cifra mezcla tenants.
- **CA-7** · Dada una consulta de serie temporal, cuando se ejecuta, entonces lleva `LIMIT` y un
  rango acotado: no se piden series sin límite.
- **CA-8** · Dado un tenant sin actividad, cuando consulta métricas, entonces recibe ceros y
  series vacías, no un error.
- **CA-9** · Dado el plan de ejecución de la consulta de agregados, cuando se analiza sobre
  datos realistas, entonces usa índices y no recorre tablas completas.
- **CA-10** · Dada la tabla de eventos de uso, cuando crece, entonces está particionada por
  rango de fecha y tiene política de retención documentada.

## Alcance

**Incluye** · Tabla de eventos de uso con su particionado, tabla de rollup o vista
materializada, proceso de refresco, `GET /metricas` con rango de fechas, indicación de frescura,
política de retención documentada, verificación del plan de ejecución.

**No incluye** · La interfaz (US-06-01). Métricas de negocio entre tenants. Exportar métricas.
Alertas por consumo.

## Notas técnicas

- Los eventos de uso los alimenta el registro de US-05-07 (tokens por petición y por tenant) más
  los eventos de subida y borrado de E03. Si esos registros no existen desde el principio, los
  agregados no se pueden reconstruir hacia atrás: por eso US-05-07 los exige.
- Tabla de eventos particionada por rango de fecha; agregados en tabla de rollup por
  `(tenant_id, día)`. El índice empieza por `tenant_id` (`.claude/docs/data.md`).
- Refresco: al escribir el evento se actualiza la fila del día, o se refresca periódicamente la
  vista materializada. La primera opción da frescura inmediata a cambio de escribir dos veces;
  la segunda es más simple y admite un margen. Se elige una, se documenta el margen y CA-5 lo
  hace visible al usuario en lugar de esconderlo.
- CA-3 se verifica con datos sembrados de varios meses, no con la base de desarrollo vacía. Un
  agregado que parece rápido con cien filas no dice nada.
- `EXPLAIN ANALYZE` sobre datos realistas antes de dar por buena la consulta
  (`.claude/docs/data.md`).
- El almacenamiento consumido se deriva de `tamano_bytes` de los documentos vivos, así que
  borrar un documento lo reduce; conviene que sea coherente con la cuota de US-01-07.
- La política de retención se define ahora, no cuando la tabla ya estorbe: qué se conserva crudo
  y por cuánto tiempo.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_metricas.py` | Devuelve KPIs y serie diaria coherentes con los eventos registrados |
| Integración | `apps/api/tests/integration/routers/test_metricas.py` | Tenant sin actividad → ceros y series vacías, no error |
| Integración | `apps/api/tests/integration/test_agregados.py` | El agregado coincide con el cálculo directo sobre los eventos |
| Integración | `apps/api/tests/integration/test_agregados.py` | `EXPLAIN ANALYZE` con datos de varios meses: usa índices, sin recorrido completo |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Ninguna cifra del tenant A incluye eventos del B |
| Integración | `apps/api/tests/integration/test_migrations.py` | La migración de eventos particionados y rollup sube y baja |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Los agregados no se calculan en cada carga de página
- [ ] `EXPLAIN ANALYZE` revisado sobre datos de varios meses
- [ ] Toda consulta acotada por `tenant_id` y con `LIMIT`
- [ ] Margen de frescura documentado y visible en la interfaz
- [ ] Política de retención documentada
- [ ] `code-reviewer` y `database-reviewer` ejecutados
