# US-05-07 · Límite de peticiones y presupuesto de tokens

**Epic** E05 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-05-01, US-01-07 · **Bloquea a** US-06-02

## Historia

Como **operador de la plataforma**, quiero **que el endpoint de chat tenga límites de
frecuencia y de tokens**, para **que un usuario no pueda agotar el presupuesto del proveedor ni
degradar el servicio para los demás**.

## Contexto

`.claude/docs/backend.md` pide rate limiting en auth, en escritura y **en el endpoint de chat**,
señalándolo como el más caro. `.claude/docs/rag.md` añade el otro control: timeout y presupuesto
de tokens explícitos por petición, y registro de tokens por petición y por tenant, que es
entrada directa a la facturación.

Son tres límites distintos y complementarios: la cuota mensual (US-01-07) impide el abuso
sostenido, la frecuencia impide la ráfaga, y el presupuesto de tokens acota el coste de una
única petición.

## Criterios de aceptación

- **CA-1** · Dado que envío mensajes más rápido que el límite configurado, cuando se supera,
  entonces recibo `429` con indicación de cuándo puedo reintentar.
- **CA-2** · Dado que he agotado mi cuota mensual de consultas, cuando envío un mensaje,
  entonces recibo `429` antes de ejecutar el retrieval y antes de llamar al proveedor.
- **CA-3** · Dado el límite de frecuencia, cuando se aplica, entonces es por tenant y no global:
  el uso de un tenant no limita a otro.
- **CA-4** · Dada una petición, cuando se construye el prompt, entonces respeta el presupuesto
  de tokens de entrada configurado.
- **CA-5** · Dada la generación, cuando se ejecuta, entonces tiene un tope de tokens de salida y
  un timeout explícito.
- **CA-6** · Dada una petición completada, cuando termina, entonces quedan registrados los
  tokens de entrada y de salida consumidos, asociados a su tenant.
- **CA-7** · Dado que se alcanza el tope de salida a mitad de la generación, cuando ocurre,
  entonces la respuesta se cierra de forma limpia y se indica que se truncó, no se corta en
  seco.
- **CA-8** · Dado un `429`, cuando llega al frontend, entonces se muestra un aviso accionable
  que distingue entre "vas demasiado rápido" y "has agotado tu cuota del mes".
- **CA-9** · Dado el registro de consumo, cuando lo consulto, entonces alimenta las métricas del
  dashboard sin necesidad de recalcular nada.
- **CA-10** · Dado el mensaje de `429`, cuando lo leo, entonces no revela los límites internos
  de otros planes ni detalles de configuración.

## Alcance

**Incluye** · Rate limiting por tenant en el endpoint de chat, comprobación de cuota antes del
retrieval, presupuesto de tokens de entrada y de salida, timeout, registro de consumo por
petición y por tenant, avisos diferenciados en el frontend.

**No incluye** · Rate limiting del resto de endpoints, que cada historia añade al suyo.
Facturación real por consumo. Selección de modelo según coste. Colas de espera cuando se supera
el límite.

## Notas técnicas

- Rate limiting en Redis, con clave por tenant. Ventana deslizante o cubo de fichas; lo
  importante es CA-3: la clave incluye el `tenant_id`, no solo la dirección IP. Un límite por IP
  castiga a varios usuarios tras la misma salida a internet y no protege de un tenant abusivo
  con muchas IPs.
- El orden de comprobaciones es deliberado y ahorra dinero: autenticación → frecuencia → cuota
  mensual → retrieval → proveedor. Cada paso es más caro que el anterior.
- El presupuesto de entrada es el mismo que usa US-05-02 CA-9 para recortar el contexto: se
  define aquí y se consume allí.
- CA-6 conecta con US-06-02: el registro de tokens por petición es la fuente de los agregados
  del dashboard. Guardarlo desde el principio evita tener que reconstruirlo después, cosa que no
  se puede hacer retroactivamente.
- CA-7: al alcanzar el tope de salida se emite igualmente el evento `done`, con marca de
  truncado. El stream nunca se abandona sin cerrar.
- Los mensajes de `429` distinguen causa (CA-8) porque la acción del usuario es distinta:
  esperar un momento o esperar al mes siguiente.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_chat_limites.py` | Superar la frecuencia → 429 con indicación de reintento |
| Integración | `apps/api/tests/integration/routers/test_chat_limites.py` | Cuota agotada → 429 antes del retrieval y sin llamar al proveedor |
| Integración | `apps/api/tests/integration/routers/test_chat_limites.py` | El límite es por tenant: el consumo de A no afecta a B |
| Unitario | `apps/api/tests/unit/services/test_chat.py` | El prompt respeta el presupuesto de entrada |
| Unitario | `apps/api/tests/unit/services/test_chat.py` | Tope de salida alcanzado → cierre limpio con marca de truncado |
| Integración | `apps/api/tests/integration/routers/test_chat_limites.py` | Los tokens consumidos quedan registrados por tenant |
| Componente | `apps/web/src/components/aviso-cuota.test.tsx` | El aviso distingue frecuencia de cuota agotada |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Límite por tenant, no solo por IP
- [ ] Comprobaciones ordenadas de más barata a más cara
- [ ] Tokens registrados por petición y por tenant
- [ ] Timeout y topes de entrada y salida explícitos
- [ ] `code-reviewer` y `fastapi-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia toca límites de uso y coste
