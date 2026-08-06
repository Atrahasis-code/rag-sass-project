# US-01-01 · Registro con correo y contraseña

**Epic** E01 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-00-03, US-00-04 · **Bloquea a** US-01-02

## Historia

Como **visitante**, quiero **crear una cuenta con mi correo y una contraseña**, para
**empezar a subir documentos y consultarlos**.

## Contexto

El alta de un usuario crea también su tenant: en este producto un usuario equivale a un
tenant (ver el alcance de `EPIC.md`). Esa creación conjunta es lo que hace que el aislamiento
de US-01-05 tenga algo que aislar desde el primer minuto.

## Criterios de aceptación

- **CA-1** · Dado un correo no registrado y una contraseña válida, cuando envío el formulario
  de registro, entonces se crean el tenant y el usuario en la misma transacción, y recibo
  `201` con el sobre uniforme.
- **CA-2** · Dado un registro exitoso, cuando inspecciono la respuesta, entonces **no**
  contiene el hash de la contraseña ni ningún token interno.
- **CA-3** · Dado un correo ya registrado, cuando intento registrarme, entonces recibo un
  error que no revela si ese correo existe en el sistema, y no se crea nada.
- **CA-4** · Dada una contraseña que no cumple la política mínima, cuando envío el formulario,
  entonces recibo `422` indicando qué requisito falla.
- **CA-5** · Dado un correo con formato inválido, cuando envío el formulario, entonces recibo
  `422` antes de tocar la base de datos.
- **CA-6** · Dada una contraseña almacenada, cuando la inspecciono en base de datos, entonces
  está hasheada con un algoritmo lento y con sal, nunca en claro ni con un hash rápido.
- **CA-7** · Dado que el tenant se crea, cuando consulto su plan, entonces es `free` por
  defecto.
- **CA-8** · Dados varios intentos de registro desde la misma dirección en poco tiempo, cuando
  se supera el límite, entonces recibo `429`.
- **CA-9** · Dado el formulario en el frontend, cuando la petición está en curso, entonces el
  botón queda deshabilitado y no se puede enviar dos veces.

## Alcance

**Incluye** · `POST /auth/register`, servicio de registro, hashing de contraseña, política
mínima de contraseña, creación transaccional de tenant + usuario, formulario de registro con
validación en cliente y servidor, rate limiting del endpoint.

**No incluye** · Verificación del correo, recuperación de contraseña, invitar usuarios a un
tenant existente. Emisión de token: eso es US-01-02 — el registro no inicia sesión
automáticamente.

## Notas técnicas

- Endpoint en `apps/api/src/routers/auth.py`; lógica en `services/auth.py`; acceso a datos por
  el repositorio base de US-00-03.
- Schemas separados por propósito (`.claude/docs/backend.md`): `RegistroRequest`,
  `UsuarioResponse`. El response model nunca expone `password_hash`.
- Hashing con Argon2 o bcrypt vía `passlib`. El coste se configura por entorno para que los
  tests no tarden un minuto.
- Tenant y usuario en una transacción: si falla la segunda inserción, no queda un tenant
  huérfano.
- CA-3 (no revelar si el correo existe) y CA-8 comparten motivo: evitar enumeración de cuentas.
  El mensaje es genérico y el tiempo de respuesta no debe delatar la diferencia.
- Formulario en `apps/web/src/app/(auth)/registro/`. La validación de cliente es comodidad, no
  seguridad: el servidor valida igual.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_auth.py` | Política de contraseña; el hash no es reversible ni se repite entre dos altas iguales |
| Integración | `apps/api/tests/integration/routers/test_auth_registro.py` | Alta correcta crea tenant + usuario con plan `free` |
| Integración | `apps/api/tests/integration/routers/test_auth_registro.py` | Correo duplicado no crea nada y no revela existencia |
| Integración | `apps/api/tests/integration/routers/test_auth_registro.py` | Fallo a mitad de la transacción no deja tenant huérfano |
| Integración | `apps/api/tests/integration/routers/test_auth_registro.py` | La respuesta no contiene `password_hash` |
| Componente | `apps/web/src/app/(auth)/registro/formulario.test.tsx` | Errores de validación visibles y botón bloqueado durante el envío |
| E2E | `e2e/alta-de-tenant.spec.ts` | Recorrido completo de registro (flujo crítico) |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Contraseñas hasheadas con algoritmo lento y sal
- [ ] Ningún response model expone hashes ni tokens
- [ ] Rate limiting activo en el endpoint
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia toca autenticación
