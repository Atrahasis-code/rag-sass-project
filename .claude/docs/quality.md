# Calidad — tests, revisión y checklist previo a commit

## Antes de escribir código

Buscar una implementación existente antes de escribir código nuevo: registro de paquetes
(PyPI, npm), docs oficiales del framework, proyectos que ya resuelvan el 80% del problema.
Adoptar o portar algo probado gana a escribirlo desde cero.

## Dónde van los tests

| Qué | Dónde |
|---|---|
| Backend unitario e integración | `apps/api/tests/` · `unit/` e `integration/`, espejando `src/` — pytest |
| Fuga entre tenants | `apps/api/tests/integration/` — pytest |
| Componentes React | junto al componente, `*.test.tsx` — `bun test` |
| Frontend ↔ API | `apps/web/tests/integration/` — `bun test`, contra la API real |
| Código compartido | junto al fuente en `packages/` — `bun test` |
| Flujos de usuario completos | `e2e/` — Playwright |

Dos runners, uno por lenguaje: **pytest** para Python, **`bun test`** para todo TypeScript.
Playwright solo para E2E, porque Bun no controla un navegador.

Todo corre dentro de los contenedores, contra el Postgres real del compose. Ver
`.claude/docs/containers.md`.

## Tests de integración frontend ↔ API

Van contra el servicio `api` real del compose (`http://api:8000`), no contra mocks de red.
El objetivo es detectar que el contrato se rompió, y un mock que se actualiza a mano nunca
detecta eso.

- Probar la forma del sobre de respuesta: `{ success, data, error, meta }`.
- Probar los códigos de error, no solo el camino feliz: 401, 403, 422, 429.
- Probar que un token de otro tenant recibe 403 o 404, nunca datos.
- Probar el stream SSE del chat: que llegan eventos `token`, que cierra con `done`, y que un
  error a mitad se propaga.
- No dependen de datos sembrados frágiles: cada test crea lo que necesita y lo limpia.

Estos tests son lentos comparados con los unitarios. Separarlos por directorio permite
correr solo `bun test src` en el bucle rápido de desarrollo.

## TDD

1. Test que falla (RED)
2. Implementación mínima (GREEN)
3. Refactor
4. Verificar cobertura ≥80%

El paso 1 lo vigila un hook: `.claude/hooks/tdd-guard.py`, registrado como `PreToolUse` sobre
`Write` y `Edit`. Al tocar un `.py`, `.ts` o `.tsx` de `apps/` o `packages/` que todavía no
tiene test, pide confirmación y señala dónde debería estar. No bloquea —se puede continuar—
porque hay casos legítimos sin test propio: Server Components asíncronos (van por E2E),
migraciones y refactores cuyo test vive en otro archivo. Quedan exentos los propios tests,
`__init__.py`, `conftest.py`, `*.d.ts`, `*.config.*` y `alembic/versions/`.

Tests obligatorios: unitarios (funciones, componentes), integración (endpoints, BD) y E2E de
los flujos críticos: alta de tenant, ingesta de documento, pregunta al asistente con citas,
carga de dashboard.

Estructura AAA y nombres que describen el comportamiento:

```python
def test_devuelve_vacio_cuando_ningun_chunk_supera_el_umbral(): ...
def test_tenant_a_no_recupera_chunks_de_tenant_b(): ...
```

## Tests que este proyecto no puede omitir

- **Fuga entre tenants**: por cada endpoint y cada método de repositorio que toque datos de
  negocio, un test que confirme que el tenant A no ve nada del B. Es el fallo más caro
  posible en este producto.
- **Retrieval por debajo del umbral**: confirma que se responde "no encontrado" en vez de
  inventar.
- **Presencia de citas**: toda respuesta con contenido lleva `source_id` válidos.
- **Error a mitad del stream** en el chat.
- **Migraciones**: `upgrade` y `downgrade` sobre datos realistas.

## Disparadores de revisión de seguridad

Invocar `security-reviewer` **antes de commit** cuando el cambio toca:

- Autenticación, autorización o resolución de tenant
- Entrada de usuario que llega al prompt del LLM (inyección de prompt)
- Consultas a base de datos
- Subida o procesado de ficheros en la ingesta
- Llamadas a APIs externas o manejo de claves
- Facturación o límites de uso

## Checklist previo a commit

- [ ] Tests escritos primero y en verde
- [ ] Cobertura ≥80%
- [ ] Sin secretos en el código; variables de entorno validadas al arranque
- [ ] Toda query nueva filtra por `tenant_id`
- [ ] Toda consulta de colección tiene `LIMIT`
- [ ] Errores manejados explícitamente, sin `except: pass` ni `catch {}` vacío
- [ ] Sin `console.log` ni `print` de depuración
- [ ] Funciones <50 líneas · archivos <800 líneas · anidamiento <4
- [ ] Mensajes de error sin filtrar esquema interno ni credenciales
- [ ] Rate limiting en endpoints nuevos que sean caros o públicos
- [ ] `code-reviewer` ejecutado

## Ramas

Una rama por historia, creada desde `main` antes de escribir la primera línea:

```
<tipo>/US-NN-MM-<slug>      feat/US-00-01-entorno-reproducible
```

El ID sale de `docs/epics/` y es inmutable, así que la rama, sus commits y la historia
quedan enlazados sin llevar la correspondencia a mano. `main` siempre desplegable: nunca se
implementa ni se refactoriza directamente sobre ella.

**Publicar en cuanto haya algo cerrado.** Un commit que solo existe en local no sirve para
volver atrás ni para revisar. En la práctica: `git push -u origin <rama>` al primer commit de
la historia, y de ahí en adelante con cada etapa del ciclo TDD.

Esto lo vigila `.claude/hooks/git-guard.py`, registrado como `PreToolUse` sobre `Write` y
`Edit`. Al tocar algo de `apps/`, `packages/`, `e2e/` o `infra/` pide confirmación si se está
en `main`, en HEAD desprendido, en una rama fuera de convención, o si la rama acumula commits
sin publicar. No bloquea, y calla cuando no hay repositorio, commits o remoto. La
documentación y `.claude/` quedan fuera: una errata en un epic no merece una rama.

## Commits

```
<tipo>: <descripción>
```

`feat` · `fix` · `refactor` · `docs` · `test` · `chore` · `perf` · `ci`

## Decisiones de arquitectura

Cambios en modelo de embeddings, estrategia de chunking, modelo de tenancy o proveedor de LLM
se documentan como ADR antes de implementarse. Skill: `architecture-decision-records`.

Skills: `tdd-workflow`, `verification-loop`, `security-review`, `production-audit`.
