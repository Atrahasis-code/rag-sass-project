# US-01-02 · Inicio de sesión y emisión de JWT

**Epic** E01 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-01-01 · **Bloquea a** US-01-03, US-01-04, US-01-05

## Historia

Como **usuario registrado**, quiero **iniciar sesión con mi correo y contraseña y recibir un
token**, para **acceder a mis documentos y a mi asistente**.

## Criterios de aceptación

- **CA-1** · Dadas credenciales correctas, cuando envío el formulario de acceso, entonces
  recibo `200`, un token de acceso y sus datos de expiración en el sobre uniforme.
- **CA-2** · Dadas credenciales incorrectas, cuando envío el formulario, entonces recibo `401`
  con un mensaje que no distingue entre "el correo no existe" y "la contraseña no coincide".
- **CA-3** · Dado un correo inexistente, cuando intento entrar, entonces el tiempo de respuesta
  es comparable al de una contraseña incorrecta: no se puede enumerar cuentas por tiempo.
- **CA-4** · Dado un token emitido, cuando lo decodifico, entonces contiene el identificador de
  usuario, el de tenant, la expiración, el emisor y la audiencia — y nada sensible más.
- **CA-5** · Dado un token con firma manipulada, cuando lo presento en un endpoint protegido,
  entonces recibo `401`.
- **CA-6** · Dado un token firmado con un algoritmo distinto al configurado, cuando lo presento,
  entonces recibo `401` — el algoritmo se valida explícitamente, no se acepta el del propio
  token.
- **CA-7** · Dado un token con emisor o audiencia que no coinciden, cuando lo presento,
  entonces recibo `401`.
- **CA-8** · Dados varios intentos fallidos consecutivos desde el mismo origen, cuando se
  supera el límite, entonces recibo `429`.
- **CA-9** · Dado un inicio de sesión correcto, cuando reviso los logs del servidor, entonces
  no aparece ni la contraseña ni el token emitido.
- **CA-10** · Dado que he iniciado sesión en el frontend, cuando recargo la página, entonces
  sigo autenticado sin volver a escribir credenciales.

## Alcance

**Incluye** · `POST /auth/login`, verificación de contraseña, emisión de JWT con las
reclamaciones necesarias, dependencia `get_current_user`, almacenamiento del token en el
cliente, formulario de acceso, rate limiting, redacción en logs.

**No incluye** · Renovación y expiración por inactividad (US-01-04). OAuth (US-01-03).
Resolución de tenant y su aplicación en endpoints de datos (US-01-05).

## Notas técnicas

- Validar del JWT: expiración, emisor, audiencia **y algoritmo** (`.claude/docs/backend.md`).
  Aceptar el algoritmo declarado dentro del propio token es la vulnerabilidad clásica de JWT.
- `JWT_SECRET` y `JWT_ALGORITHM` vienen del objeto de configuración validado en US-00-02.
- Token en cookie `HttpOnly`, `Secure` y `SameSite`, no en `localStorage`: así el JavaScript
  de la página no puede leerlo, lo que limita el daño de un XSS. Es también lo que hace que
  CA-10 funcione sin código de rehidratación.
- `get_current_user` vive en `apps/api/src/core/deps.py` y es la base sobre la que US-01-05
  construye `get_current_tenant`.
- En el frontend, el estado de sesión se lee en Server Components; no se duplica en un store
  de cliente (`.claude/docs/frontend.md`).
- Redacción de logs: credenciales, cookies y cabeceras de autorización, según US-00-02.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/core/test_jwt.py` | Firma manipulada, algoritmo cambiado, emisor y audiencia incorrectos → rechazo |
| Unitario | `apps/api/tests/unit/core/test_jwt.py` | El token no contiene datos sensibles más allá de los identificadores |
| Integración | `apps/api/tests/integration/routers/test_auth_login.py` | Credenciales correctas → 200 con token; incorrectas → 401 indistinguible |
| Integración | `apps/api/tests/integration/routers/test_auth_login.py` | Superar el límite de intentos → 429 |
| Frontend ↔ API | `apps/web/tests/integration/login.test.ts` | 401 devuelve el sobre uniforme y el cliente lo interpreta |
| Componente | `apps/web/src/app/(auth)/acceso/formulario.test.tsx` | Error de credenciales visible, sin perder el correo escrito |
| E2E | `e2e/alta-de-tenant.spec.ts` | Registro → acceso → área privada |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Algoritmo, emisor, audiencia y expiración validados explícitamente
- [ ] Token en cookie `HttpOnly`, nunca en `localStorage`
- [ ] Contraseñas y tokens redactados en los logs
- [ ] Rate limiting activo en el endpoint
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia toca autenticación
