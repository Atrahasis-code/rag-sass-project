# E01 · Autenticación y plan

**Estado** Pendiente · **Historias** 7 · **Depende de** E00

## Objetivo

Que un usuario pueda crear su cuenta, entrar con correo o con un proveedor OAuth, mantener
una sesión que caduca por inactividad, y ver y respetar los límites de su plan — con cada
petición resuelta a un tenant del que no puede salirse.

## Requisitos de usuario cubiertos

- **Registro y acceso** — registrarse e iniciar sesión con correo y contraseña, o mediante un
  proveedor OAuth (Google o GitHub).
- **Gestión de sesión** — permanecer autenticado mediante un token seguro (JWT) que expire
  automáticamente por inactividad.
- **Control de suscripción** — visualizar el plan actual (gratuito o premium) y los límites de
  la cuenta: documentos y consultas mensuales.

## Alcance

**Incluye**

- Registro, inicio de sesión y cierre de sesión
- Un proveedor OAuth
- Emisión, renovación y expiración de JWT por inactividad
- `get_current_tenant` como dependencia obligatoria de todo endpoint de datos
- Pantalla de perfil con plan y consumo
- Aplicación real de las cuotas del plan

**No incluye**

- Pasarela de pago, checkout ni webhooks de facturación. El plan vive en la columna `plan` de
  `tenants` y se cambia por semilla o a mano: decisión tomada para el alcance de portafolio.
- Recuperación de contraseña y verificación por correo: exigen proveedor de email y no aportan
  nada que no demuestren ya el registro y el login.
- Roles y permisos dentro de un mismo tenant. Un usuario, un tenant, todo el acceso.
- Autenticación en dos pasos.

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-01-01](US-01-01-registro-con-correo.md) | Registro con correo y contraseña | Must | M | US-00-03, US-00-04 |
| [US-01-02](US-01-02-inicio-de-sesion-jwt.md) | Inicio de sesión y emisión de JWT | Must | M | US-01-01 |
| [US-01-03](US-01-03-acceso-con-oauth.md) | Acceso con proveedor OAuth | Should | L | US-01-02 |
| [US-01-04](US-01-04-expiracion-de-sesion.md) | Expiración de sesión por inactividad | Must | M | US-01-02 |
| [US-01-05](US-01-05-resolucion-de-tenant.md) | Resolución de tenant y aislamiento | Must | M | US-01-02 |
| [US-01-06](US-01-06-perfil-plan-y-limites.md) | Perfil con plan y límites de la cuenta | Must | S | US-01-05, US-02-03 |
| [US-01-07](US-01-07-aplicacion-de-cuotas.md) | Aplicación de cuotas | Must | M | US-01-05 |

US-01-06 es la única historia del epic que depende de otro epic: necesita el shell de US-02-03
para tener dónde vivir. E02 no depende de E01, así que ambos pueden avanzar en paralelo; si se
prefiere una secuencia estricta, US-01-06 se cierra después de E02 sin bloquear el resto de E01.

## Invariantes aplicables

| Invariante | Cómo se verifica en este epic |
|---|---|
| 1 · Aislamiento por tenant | US-01-05 hace `get_current_tenant` obligatoria; cada endpoint del epic lleva su test de fuga |
| 4 · Sobre de respuesta uniforme | Los errores de auth (401, 403, 422, 429) usan el sobre de US-00-04, no formatos propios |
| 5 · Secretos solo por entorno | `JWT_SECRET` y las credenciales de OAuth se validan al arranque (US-00-02) y nunca llegan al cliente |

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Registrar OAuth requiere credenciales en la consola del proveedor | Bloquea US-01-03 en local | El resto del epic no depende de OAuth. US-01-03 es *Should* y puede quedarse por detrás sin frenar E02 ni E03 |
| Un endpoint nuevo que olvida `get_current_tenant` | Fuga entre tenants — el fallo más caro del producto | Test de fuga obligatorio por endpoint, y revisión con `security-reviewer` antes de cada commit del epic |
| Confundir expiración del token con inactividad | Sesiones que no caducan o que caducan escribiendo | US-01-04 separa TTL de acceso y ventana de inactividad, con test de reloj simulado |

## Módulos de referencia

- `.claude/docs/backend.md` — dependencias, validación de JWT, CORS, rate limiting, schemas
- `.claude/docs/data.md` — tenancy, unicidad compuesta, RLS
- `.claude/docs/frontend.md` — frontera servidor/cliente, dónde vive el estado de auth
- `.claude/docs/quality.md` — disparadores de revisión de seguridad y tests obligatorios

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] E2E del alta de tenant en verde (flujo crítico de `.claude/docs/quality.md`)
- [ ] Un test de fuga por cada endpoint introducido en el epic
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` ejecutado sobre el conjunto
- [ ] `security-reviewer` ejecutado — el epic entero es un disparador
