# US-00-02 · Configuración y secretos validados al arranque

**Epic** E00 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-00-01 · **Bloquea a** US-00-03, US-01-02, US-04-04

## Historia

Como **operador de la plataforma**, quiero **que el servicio se niegue a arrancar si falta
una variable de entorno requerida o tiene un valor inválido**, para **enterarme en el
arranque y no cuando un usuario dispara la ruta que la usaba**.

## Contexto

Invariante 5 de `CLAUDE.md`: secretos solo por entorno, validados al arranque, nunca en código
ni en cliente. Una clave de LLM ausente que solo revienta al primer mensaje del chat es un
fallo diferido que se descubre en el peor momento posible.

## Criterios de aceptación

- **CA-1** · Dado un entorno al que le falta una variable requerida, cuando arranca la API,
  entonces el proceso termina con código distinto de cero y un mensaje que nombra la variable
  que falta.
- **CA-2** · Dado un entorno con una variable de tipo incorrecto (por ejemplo un puerto no
  numérico o una URL malformada), cuando arranca la API, entonces falla igual que en CA-1,
  con el nombre del campo y la razón.
- **CA-3** · Dado el arranque fallido, cuando leo el mensaje de error, entonces **no** contiene
  el valor de ningún secreto, solo su nombre.
- **CA-4** · Dado un secreto cargado en configuración, cuando se registra en el log o se
  serializa el objeto de configuración, entonces aparece redactado.
- **CA-5** · Dado un entorno de desarrollo, cuando no defino una variable **opcional**,
  entonces se usa su valor por defecto documentado y el arranque continúa.
- **CA-6** · Dado el código del frontend, cuando se compila el bundle, entonces ninguna
  variable con secreto llega al cliente; solo las explícitamente marcadas como públicas.
- **CA-7** · Dado `.env.example`, cuando lo comparo con el esquema de configuración, entonces
  contiene todas las variables requeridas, sin valores reales.

## Alcance

**Incluye** · Objeto de configuración con Pydantic Settings en `apps/api/src/core/config.py`,
validación en el arranque de `create_app()`, redacción en logs, separación de variables
públicas y privadas en el frontend, `.env.example` completo.

**No incluye** · Gestor de secretos externo (Vault, Secrets Manager): fuera de alcance para un
proyecto de portafolio. Rotación de claves.

## Notas técnicas

- `Settings(BaseSettings)` de Pydantic v2, instanciado una vez en `create_app()`, no en import
  time (`.claude/docs/backend.md`: nada de estado global al importar).
- Variables previstas en esta fase: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET`,
  `JWT_ALGORITHM`, `ACCESS_TOKEN_TTL`, `IDLE_SESSION_TTL`, `CORS_ORIGINS`, `ENVIRONMENT`,
  `LOG_LEVEL`. Las de OAuth llegan en US-01-03 y las del proveedor de embeddings y LLM en
  US-04-04 y US-05-01 — cada historia añade las suyas al esquema y a `.env.example`.
- Redacción: tipo `SecretStr` para todo secreto, más un filtro de logging que tape
  credenciales, cookies y cabeceras de autorización (`.claude/docs/backend.md`).
- Frontend: solo `NEXT_PUBLIC_*` cruza al cliente. Los módulos que leen configuración de
  servidor se marcan con `import "server-only"` para que el bundler falle si un componente
  cliente los importa (`.claude/docs/frontend.md`).
- CORS por entorno; nunca wildcard combinado con credenciales.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/core/test_config.py` | Falta una variable requerida → error de validación que la nombra |
| Unitario | `apps/api/tests/unit/core/test_config.py` | Tipo inválido → error con el campo y la razón |
| Unitario | `apps/api/tests/unit/core/test_config.py` | Variable opcional ausente → valor por defecto |
| Unitario | `apps/api/tests/unit/core/test_config.py` | `repr` de la configuración y salida de log no contienen el valor del secreto |
| Unitario | `apps/api/tests/unit/core/test_config.py` | Toda variable requerida del esquema aparece en `.env.example` |
| Componente | `apps/web/src/lib/env.test.ts` | Solo las variables públicas son accesibles desde el cliente |

## Definición de hecho

- [x] Tests escritos primero (RED) y ahora en verde
- [x] Cobertura ≥80% en lo tocado
- [x] Ningún secreto en código ni en el repositorio; `.env` ignorado por git
- [x] Mensajes de error sin filtrar valores de secretos
- [x] `.env.example` sincronizado con el esquema y verificado por test
- [x] `code-reviewer` ejecutado
- [x] `security-reviewer` ejecutado — la historia toca manejo de claves
