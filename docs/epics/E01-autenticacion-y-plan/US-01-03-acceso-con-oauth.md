# US-01-03 · Acceso con proveedor OAuth

**Epic** E01 · **Prioridad** Should · **Talla** L
**Bloqueada por** US-01-02 · **Bloquea a** —

## Historia

Como **visitante**, quiero **entrar con mi cuenta de Google o de GitHub**, para **no tener
que crear ni recordar otra contraseña**.

## Contexto

El requisito original acepta cualquiera de los dos proveedores. Se implementa **uno** y se
deja la capa preparada para añadir el segundo sin reescribir el flujo: dos proveedores no
demuestran nada que no demuestre uno, y duplican el trabajo de credenciales.

Es la única historia del epic marcada como *Should*: depende de credenciales registradas en la
consola del proveedor, y si eso se atasca no debe frenar E02 ni E03.

## Criterios de aceptación

- **CA-1** · Dado que pulso "Entrar con «proveedor»", cuando se inicia el flujo, entonces soy
  redirigido al proveedor con un parámetro `state` aleatorio y de un solo uso.
- **CA-2** · Dada la vuelta del proveedor, cuando el `state` no coincide con el emitido,
  entonces la petición se rechaza y no se crea ni se autentica ninguna cuenta.
- **CA-3** · Dado un usuario nuevo que vuelve del proveedor con éxito, cuando se procesa el
  callback, entonces se crean tenant y usuario con `proveedor_auth` del proveedor y
  `password_hash` nulo, y quedo autenticado.
- **CA-4** · Dado un usuario que ya se registró antes con ese mismo correo por OAuth, cuando
  vuelve a entrar, entonces se reutiliza su cuenta y no se crea un tenant nuevo.
- **CA-5** · Dado un correo ya registrado con contraseña, cuando intento entrar por OAuth con
  ese correo, entonces se aplica una única regla decidida y documentada en el código —vincular
  o rechazar—, nunca crear un segundo tenant en silencio.
- **CA-6** · Dado que el proveedor devuelve un error o el usuario cancela, cuando vuelvo a la
  aplicación, entonces veo un mensaje accionable y puedo reintentar o usar correo y contraseña.
- **CA-7** · Dado un flujo completado, cuando recibo la sesión, entonces es exactamente la
  misma que emite US-01-02: mismo token, mismas reclamaciones, misma cookie.
- **CA-8** · Dadas las credenciales del proveedor, cuando reviso el bundle del cliente,
  entonces el secreto no aparece: solo el identificador público.
- **CA-9** · Dada la URL de callback, cuando llega una petición con una URL de redirección no
  incluida en la lista permitida, entonces se rechaza.

## Alcance

**Incluye** · Un proveedor OAuth, inicio del flujo, callback, `state` de un solo uso,
resolución de cuenta existente frente a nueva, integración con la sesión de US-01-02, botón en
la pantalla de acceso.

**No incluye** · El segundo proveedor. Vinculación de varios proveedores a una misma cuenta
desde el perfil. Sincronización de avatar o datos del perfil del proveedor.

## Notas técnicas

- `GET /auth/oauth/{proveedor}/inicio` y `GET /auth/oauth/{proveedor}/callback` en
  `apps/api/src/routers/auth.py`. El nombre del proveedor va en la ruta desde el principio para
  que añadir el segundo sea configuración, no un endpoint nuevo.
- `state` firmado o guardado en Redis con expiración corta y consumo único: es la defensa
  contra CSRF en el flujo OAuth, y sin él CA-2 no se puede cumplir.
- El intercambio de código por token va **de servidor a servidor**. El secreto del cliente
  nunca sale del backend; en el frontend solo vive el identificador público.
- `CLIENT_ID` y `CLIENT_SECRET` se añaden al esquema de configuración de US-00-02 y a
  `.env.example`, sin valores reales.
- La creación de tenant + usuario reutiliza el mismo servicio transaccional de US-01-01: no se
  duplica la lógica de alta.
- Lista blanca de URLs de redirección, comparada por igualdad exacta y no por prefijo — un
  `startswith` deja pasar dominios que empiezan igual.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_oauth.py` | `state` inválido, ausente o reutilizado → rechazo |
| Unitario | `apps/api/tests/unit/services/test_oauth.py` | URL de redirección fuera de la lista → rechazo, incluidas las que comparten prefijo |
| Integración | `apps/api/tests/integration/routers/test_auth_oauth.py` | Callback correcto con proveedor simulado crea tenant + usuario y emite la sesión estándar |
| Integración | `apps/api/tests/integration/routers/test_auth_oauth.py` | Segundo acceso del mismo usuario reutiliza la cuenta, no crea tenant nuevo |
| Integración | `apps/api/tests/integration/routers/test_auth_oauth.py` | Correo ya registrado con contraseña sigue la regla documentada |
| Integración | `apps/api/tests/integration/routers/test_auth_oauth.py` | Error del proveedor → mensaje accionable, sin sesión emitida |
| Componente | `apps/web/src/app/(auth)/acceso/boton-oauth.test.tsx` | El botón inicia el flujo y muestra el estado de carga |

El proveedor se simula en los tests: no se depende de la red ni de credenciales reales para
que la suite pase.

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] `state` de un solo uso verificado en el callback
- [ ] Secreto del cliente solo en el servidor; ausente del bundle
- [ ] Lista blanca de redirecciones por igualdad exacta
- [ ] La sesión emitida es idéntica a la de US-01-02
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia toca autenticación y APIs externas
