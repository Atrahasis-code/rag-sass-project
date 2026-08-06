# Enrutado de agentes y skills

Qué invocar según la tarea. El inventario está podado a lo que este stack usa: 28 agentes y
74 skills activos; el resto vive archivado en `.claude/_disabled/`.

## Por tarea

| Tarea | Agente | Skill |
|---|---|---|
| Endpoint o servicio FastAPI | `fastapi-reviewer` | `fastapi-patterns`, `api-design` |
| Python general | `python-reviewer` | `python-patterns`, `python-testing` |
| Componente React / Next.js | `react-reviewer` | `react-patterns`, `frontend-patterns` |
| TypeScript general | `typescript-reviewer` | — |
| Esquema, query o migración | `database-reviewer` | `postgres-patterns`, `database-migrations` |
| Gráficos, KPIs y dashboards | — | `dataviz` (built-in), `dashboard-builder` |
| Diseño de UI con shadcn | — | `ui-ux-pro-max:design`, `design-system` |
| Retrieval, embeddings, evals | `mle-reviewer` | `iterative-retrieval`, `eval-harness` |
| Coste de tokens del asistente | — | `cost-aware-llm-pipeline` |
| Auth, tenancy, entrada de usuario | `security-reviewer` | `security-review`, `security-scan` |
| Feature nueva o bugfix | `tdd-guide` | `tdd-workflow` |
| Accesibilidad | `a11y-architect` | `frontend-a11y`, `accessibility` |
| Contenedores y despliegue | — | `docker-patterns`, `deployment-patterns` |
| Bun: instalación, scripts, build | — | `bun-runtime` |
| Build roto | `build-error-resolver`, `react-build-resolver` | — |
| E2E | `e2e-runner` | `e2e-testing`, `browser-qa` |
| Rendimiento | `performance-optimizer` | `react-performance`, `benchmark` |
| Diseño de arquitectura | `architect`, `code-architect` | `architecture-decision-records` |
| Planificar algo grande | `planner` | — |
| Entender código existente | `code-explorer` | `codebase-onboarding`, `repo-scan` |
| Limpieza y simplificación | `code-simplifier`, `refactor-cleaner` | — |
| Errores tragados en silencio | `silent-failure-hunter` | `error-handling` |
| Documentación | `doc-updater` | `documentation-lookup` |
| Facturación y suscripciones | — | `customer-billing-ops`, `finance-billing-ops` |

## Automáticos, sin que haga falta pedirlos

- **Tras escribir o modificar código** → `code-reviewer`
- **Antes de commit** que toque auth, tenancy, entrada de usuario que llegue al prompt del
  LLM, consultas a BD, subida de ficheros o facturación → `security-reviewer`
- **Feature nueva o bugfix** → `tdd-guide`, tests antes que implementación
- **Decisión de arquitectura** → `architect`

## Reactivar algo archivado

```
mv .claude/_disabled/skills/<nombre> .claude/skills/
mv .claude/_disabled/agents/<nombre>.md .claude/agents/
```

Surte efecto en la siguiente sesión. Antes de añadir una skill nueva, comprobar si ya está
archivada una que cubra el caso.

## Coste

Cada skill activa cuesta ~55 tokens de contexto en toda sesión, y cada agente ~80. Mantener
el inventario podado es lo que sostiene el presupuesto de contexto del proyecto. Auditar con
la skill `context-budget`.
