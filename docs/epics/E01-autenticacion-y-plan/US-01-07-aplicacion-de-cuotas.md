# US-01-07 · Aplicación de cuotas

**Epic** E01 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-01-05 · **Bloquea a** US-03-03, US-05-07

## Historia

Como **operador de la plataforma**, quiero **que los límites del plan se apliquen de verdad
en el servidor**, para **que una cuenta gratuita no pueda consumir recursos sin tope**.

## Contexto

El requisito habla de "límites de la cuenta: cantidad máxima de documentos o consultas
mensuales". Mostrarlos (US-01-06) sin aplicarlos convierte el plan en decoración. Aquí se
implementa el servicio que los hace reales y del que dependen la subida de documentos
(US-03-03) y el chat (US-05-07).

## Criterios de aceptación

- **CA-1** · Dado un tenant que ha alcanzado su tope de documentos, cuando intenta subir uno
  más, entonces recibe `429` con un mensaje que dice qué límite se superó y cuándo se reinicia.
- **CA-2** · Dado un tenant que ha alcanzado su tope de consultas del mes, cuando envía otra
  pregunta al asistente, entonces recibe `429` con el mismo formato de error.
- **CA-3** · Dado un tenant por debajo de sus topes, cuando consume, entonces el contador
  correspondiente se incrementa en uno y la operación continúa.
- **CA-4** · Dado el cambio de mes, cuando se consulta el consumo de consultas, entonces el
  contador mensual parte de cero sin ninguna tarea manual.
- **CA-5** · Dado un documento eliminado, cuando se recalcula el consumo de documentos,
  entonces libera cupo — el tope de documentos es de existencias, no acumulativo.
- **CA-6** · Dada una consulta ya realizada, cuando se borra la conversación, entonces el
  consumo mensual de consultas **no** disminuye: es acumulativo dentro del mes.
- **CA-7** · Dadas dos peticiones simultáneas del mismo tenant justo en el límite, cuando se
  procesan, entonces solo una pasa: el control no se puede saltar por concurrencia.
- **CA-8** · Dado el consumo de un tenant, cuando se consulta o se incrementa, entonces la
  operación está siempre acotada a su `tenant_id`.
- **CA-9** · Dado un plan `premium`, cuando se aplican los límites, entonces usa los topes de
  su plan sin ninguna rama especial escrita a mano por plan.
- **CA-10** · Dado que se supera un límite, cuando el frontend recibe el `429`, entonces
  muestra un aviso accionable que enlaza al perfil, no un error genérico.

## Alcance

**Incluye** · `services/cuotas.py` con lectura de consumo y comprobación previa al consumo,
contadores por tenant, reinicio mensual, dependencia reutilizable para endpoints con cuota,
excepción `QuotaExceededError` → 429 (ya prevista en US-00-04), aviso en el frontend.

**No incluye** · Facturación por exceso, planes personalizados, límites por usuario dentro del
tenant, rate limiting por segundo — eso es otra cosa y vive en US-05-07.

## Notas técnicas

- Topes por plan en configuración (US-00-02), no incrustados en código: cambiar un tope no
  debería tocar la lógica.
- Dos naturalezas distintas de contador, y conviene no unificarlas:
  - **Documentos** — de existencias. Se cuenta lo que hay ahora (`SELECT COUNT` acotado por
    tenant), por eso borrar libera cupo (CA-5).
  - **Consultas** — de flujo. Contador mensual en Redis con clave por tenant y periodo
    (`cuota:{tenant_id}:consultas:{aaaa-mm}`) y expiración natural al cambiar el mes, lo que
    resuelve CA-4 sin tarea programada.
- CA-7 exige que el incremento sea atómico. `INCR` de Redis lo es; una lectura seguida de
  escritura desde Python no. Para el contador de existencias, comprobar e insertar dentro de
  la misma transacción.
- La comprobación va **antes** de gastar el recurso caro: antes de guardar el fichero, antes de
  llamar al proveedor de embeddings, antes de llamar al LLM.
- El mismo servicio alimenta la pantalla de US-01-06: una sola fuente de verdad.
- El mensaje de `429` incluye el límite alcanzado y el momento de reinicio, sin filtrar
  detalles internos.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_cuotas.py` | Por debajo del tope permite; en el tope bloquea con `QuotaExceededError` |
| Unitario | `apps/api/tests/unit/services/test_cuotas.py` | Con reloj simulado: al cambiar de mes el contador de consultas parte de cero |
| Unitario | `apps/api/tests/unit/services/test_cuotas.py` | Borrar un documento libera cupo; borrar una conversación no devuelve consultas |
| Integración | `apps/api/tests/integration/test_cuotas.py` | Dos peticiones concurrentes en el límite: solo una pasa |
| Integración | `apps/api/tests/integration/test_cuotas.py` | El `429` respeta el sobre uniforme e indica límite y reinicio |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El consumo del tenant A no se ve afectado por la actividad de B |
| Componente | `apps/web/src/components/aviso-cuota.test.tsx` | El aviso de límite es accionable y enlaza al perfil |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Incremento atómico verificado con test de concurrencia
- [ ] La comprobación ocurre antes de consumir el recurso caro
- [ ] Topes en configuración, sin ramas por plan escritas a mano
- [ ] Toda operación de consumo acotada por `tenant_id`
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia toca límites de uso
