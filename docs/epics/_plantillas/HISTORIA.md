# US-0N-0M · Título de la historia

**Epic** E0N · **Prioridad** Must/Should/Could · **Talla** S/M/L
**Bloqueada por** US-… (o `—`) · **Bloquea a** US-… (o `—`)

## Historia

Como **rol**, quiero **acción**, para **beneficio**.

## Contexto

Por qué existe la historia y qué decisión previa la condiciona. Si un valor viene de
`.claude/docs/`, se cita la ruta en vez de duplicarlo aquí — así no hay dos fuentes de
verdad que se desincronicen.

## Criterios de aceptación

Numerados, verificables y en Gherkin. Cada uno debe poder convertirse en un test que falle
antes de escribir la implementación.

- **CA-1** · Dado … Cuando … Entonces …
- **CA-2** · Dado … Cuando … Entonces …

Obligatorio cubrir el camino triste, no solo el feliz: error del proveedor, colección vacía,
límite excedido, permiso denegado, entrada inválida.

## Alcance

**Incluye** · …

**No incluye** · … (y dónde se cubre)

## Notas técnicas

Lo que hace la historia implementable sin volver a preguntar: endpoints y verbos, rutas de
archivo previstas, nombres de schema, columnas, eventos SSE, dependencias de FastAPI o hooks
de React que ya existen y hay que reutilizar.

## Tests exigidos

Ubicación concreta según `.claude/docs/quality.md`, no "hay que testear esto".

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/…` | … |
| Integración | `apps/api/tests/integration/…` | … |
| Fuga entre tenants | `apps/api/tests/integration/…` | Tenant A no ve nada de B |
| Componente | junto al componente, `*.test.tsx` | … |
| E2E | `e2e/…` | … |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Toda query nueva filtra por `tenant_id` y toda consulta de colección lleva `LIMIT`
- [ ] Sin secretos en código; variables de entorno validadas al arranque
- [ ] Errores manejados explícitamente, sin `except: pass` ni `catch {}` vacío
- [ ] Funciones <50 líneas · archivos <800 líneas · anidamiento <4
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` si toca auth, datos de tenant, ficheros de usuario o cuotas
