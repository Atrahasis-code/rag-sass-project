# US-00-05 · Arnés de tests y cobertura

**Epic** E00 · **Prioridad** Must · **Talla** L
**Bloqueada por** US-00-01, US-00-03 · **Bloquea a** toda historia posterior (TDD lo exige)

## Historia

Como **desarrollador**, quiero **poder escribir un test que falla antes de escribir código en
cualquiera de las tres capas**, para **que el flujo RED → GREEN → refactor sea posible desde
la primera historia de producto**.

## Contexto

`.claude/docs/quality.md` fija dos runners —pytest para Python, `bun test` para todo
TypeScript— más Playwright para E2E, y exige que todo corra dentro de los contenedores contra
el Postgres real del compose, nunca contra SQLite. `.claude/docs/frontend.md` documenta el
punto de fricción real: los stubs de Next.js en el preload de Bun.

Esta historia monta ese andamiaje. Si se difiere, las primeras historias se escriben sin test
y el proyecto arranca ya incumpliendo su propia regla.

## Criterios de aceptación

- **CA-1** · Dado el entorno levantado, cuando ejecuto `docker compose exec api pytest`,
  entonces la suite corre contra el Postgres del compose y termina en verde.
- **CA-2** · Dado un test de integración de backend, cuando termina, entonces sus cambios se
  revierten por rollback de transacción, sin recrear la base entre tests.
- **CA-3** · Dado que se paraleliza con `pytest-xdist`, cuando corren varios workers, entonces
  cada uno usa su propio esquema o base y no interfiere con los demás.
- **CA-4** · Dado el contenedor `web`, cuando ejecuto `bun test`, entonces los tests de
  componente pasan con el DOM registrado y los stubs de `next/font`, `next/image` y
  `next/navigation` activos.
- **CA-5** · Dado un componente que importa CSS o SVG, cuando se ejecuta bajo `bun test`,
  entonces la importación se resuelve a un módulo vacío y no rompe la suite.
- **CA-6** · Dado `bun test tests/integration`, cuando se ejecuta, entonces las peticiones van
  a `http://api:8000` real por la red del compose, sin mocks de red.
- **CA-7** · Dado `docker compose --profile e2e run --rm e2e`, cuando se ejecuta, entonces
  Playwright arranca contra los servicios del compose y el perfil `e2e` no se levanta en el
  `up` de desarrollo.
- **CA-8** · Dado que la cobertura de un runner cae por debajo del 80%, cuando se ejecuta con
  el flag de cobertura, entonces el comando falla — el umbral es una puerta, no un informe.
- **CA-9** · Dado un test de fuga entre tenants, cuando lo escribo, entonces existe una
  fixture que crea dos tenants con datos propios sin que yo la monte a mano.

## Alcance

**Incluye** · Configuración de pytest (`conftest.py`, fixtures de sesión, transacción por test,
cliente asíncrono, fixture de dos tenants), `bunfig.toml` con preload y umbral,
`apps/web/tests/setup.ts` con los stubs de Next.js y el plugin de CSS/SVG, configuración de
Playwright y el servicio `e2e`, un test de humo por capa que demuestre que el arnés funciona.

**No incluye** · Los tests de las historias de producto. Un pipeline en un proveedor de CI
concreto: CI usa el mismo `compose.yaml` que local, y si necesita su propio Dockerfile es que
el entorno de dev ha divergido (`.claude/docs/containers.md`).

## Notas técnicas

- Cliente de test asíncrono para app asíncrona. Sobrescribir la dependencia **exacta** usada en
  `Depends` y limpiar `app.dependency_overrides` al terminar cada test
  (`.claude/docs/backend.md`).
- Base de datos de test separada de la de desarrollo; aislamiento por transacción con rollback.
- `bunfig.toml` en `apps/web/`:
  ```toml
  [test]
  preload = ["./tests/setup.ts"]
  coverageThreshold = 0.8
  ```
- `tests/setup.ts` registra el DOM con `@happy-dom/global-registrator` y, en el mismo preload,
  los stubs de `useRouter` y `useSearchParams`. Es fricción de Next.js, no de Bun.
- Importaciones de CSS y SVG resueltas con `Bun.plugin()` en el preload.
- Los Server Components asíncronos no se testean bien en ningún runner: se cubren por E2E. El
  arnés no intenta forzarlo.
- Fixture `dos_tenants` como base de todos los tests de fuga: la usarán E01 a E06.
- Flujos E2E que este arnés debe poder ejecutar (se escriben en sus epics): alta de tenant,
  ingesta de documento, pregunta al asistente con citas, carga de dashboard.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/test_arnes.py` | Test de humo: la suite corre y las fixtures se resuelven |
| Integración | `apps/api/tests/integration/test_arnes_db.py` | Se escribe una fila, y tras el test la base vuelve a su estado previo |
| Integración | `apps/api/tests/integration/test_arnes_db.py` | La fixture de dos tenants crea datos separados y consultables |
| Componente | `apps/web/src/app/page.test.tsx` | Test de humo con DOM registrado y stubs de Next.js activos |
| Frontend ↔ API | `apps/web/tests/integration/health.test.ts` | Alcanza `http://api:8000/health` real y valida la forma del sobre |
| E2E | `e2e/humo.spec.ts` | La aplicación carga en el navegador contra los servicios del compose |

## Definición de hecho

- [x] Tests escritos primero (RED) y ahora en verde
- [x] Los cuatro comandos de `CLAUDE.md` funcionan: `pytest`, `bun test`,
      `bun test tests/integration`, perfil `e2e`
- [x] El umbral de cobertura del 80% falla el comando cuando no se alcanza, en ambos runners
- [x] Ningún test corre contra SQLite ni contra una base local
- [x] `app.dependency_overrides` se limpia al terminar cada test
- [ ] `code-reviewer` ejecutado
