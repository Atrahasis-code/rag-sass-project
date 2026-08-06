# US-01-04 · Expiración de sesión por inactividad

**Epic** E01 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-01-02 · **Bloquea a** —

## Historia

Como **usuario**, quiero **que mi sesión se cierre sola si dejo de usar la aplicación**, para
**que nadie pueda seguir usándola desde un equipo que dejé abierto**.

## Contexto

El requisito pide un JWT que expire **automáticamente por inactividad**. Son dos relojes
distintos y confundirlos es el error habitual: el TTL del token de acceso limita cuánto vale
un token robado; la ventana de inactividad mide cuánto hace que el usuario no interactúa. Un
token de acceso corto que se renueva sin límite jamás caduca por inactividad.

## Criterios de aceptación

- **CA-1** · Dado un token de acceso caducado, cuando lo presento en un endpoint protegido,
  entonces recibo `401`.
- **CA-2** · Dado un token de acceso caducado pero una sesión dentro de la ventana de
  inactividad, cuando el cliente pide renovación, entonces recibo un token nuevo y sigo dentro.
- **CA-3** · Dada una sesión sin actividad durante más tiempo que la ventana configurada,
  cuando pido renovación, entonces recibo `401` y tengo que volver a autenticarme.
- **CA-4** · Dada cualquier petición autenticada válida, cuando se procesa, entonces la marca
  de última actividad de la sesión se actualiza.
- **CA-5** · Dado que la sesión caduca mientras tengo la aplicación abierta, cuando ocurre la
  siguiente petición, entonces el frontend me lleva a la pantalla de acceso con un aviso de
  sesión expirada, sin pantalla en blanco ni error crudo.
- **CA-6** · Dado que cierro sesión explícitamente, cuando se procesa, entonces la sesión queda
  invalidada en el servidor y el token anterior deja de servir, aunque no haya expirado.
- **CA-7** · Dada la renovación, cuando se emite el token nuevo, entonces el anterior deja de
  ser válido: no quedan dos tokens vivos por renovación.
- **CA-8** · Dadas varias pestañas abiertas, cuando una renueva la sesión, entonces las demás
  siguen funcionando sin cerrarse.
- **CA-9** · Dado el cierre de sesión, cuando reviso las cookies, entonces la de sesión se
  elimina en el cliente.

## Alcance

**Incluye** · TTL de acceso y ventana de inactividad configurables, endpoint de renovación,
registro de última actividad, invalidación en servidor, `POST /auth/logout`, manejo del 401 en
el cliente con redirección y aviso.

**No incluye** · "Recordarme" con sesión de larga duración. Listado y revocación de sesiones
activas desde el perfil. Cierre de sesión en todos los dispositivos.

## Notas técnicas

- Dos valores en configuración (US-00-02): `ACCESS_TOKEN_TTL` corto —minutos— e
  `IDLE_SESSION_TTL` —la ventana de inactividad, en horas—.
- El estado de sesión vive en Redis con expiración deslizante: cada petición autenticada la
  refresca, y si nadie la toca, Redis la expira solo. Esa expiración **es** la ventana de
  inactividad, y es también lo que permite invalidar en servidor (CA-6, CA-7), imposible con
  un JWT sin estado.
- Rotación en la renovación: se emite token nuevo y se invalida el anterior en el mismo paso.
- CA-8 sale gratis si la sesión está en cookie compartida por el dominio y la renovación es
  idempotente dentro de una ventana corta; conviene comprobarlo, no asumirlo.
- El cliente intercepta el `401` en un solo sitio (capa de fetch), no endpoint por endpoint.
- El endpoint de renovación necesita rate limiting: es público de facto.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_sesion.py` | Con reloj simulado: token caducado dentro de la ventana renueva; fuera de la ventana no |
| Unitario | `apps/api/tests/unit/services/test_sesion.py` | La renovación invalida el token anterior |
| Integración | `apps/api/tests/integration/routers/test_auth_sesion.py` | Petición autenticada actualiza la última actividad |
| Integración | `apps/api/tests/integration/routers/test_auth_sesion.py` | `logout` invalida la sesión: el token que antes servía ahora da 401 |
| Frontend ↔ API | `apps/web/tests/integration/sesion-expirada.test.ts` | El 401 se traduce en redirección a acceso con aviso |
| E2E | `e2e/sesion.spec.ts` | Sesión expirada durante la navegación lleva a la pantalla de acceso |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] TTL de acceso e inactividad son dos parámetros distintos y configurables
- [ ] El cierre de sesión invalida en servidor, no solo borra la cookie
- [ ] El 401 se maneja en un único punto del cliente
- [ ] Rate limiting en el endpoint de renovación
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia toca gestión de sesión
