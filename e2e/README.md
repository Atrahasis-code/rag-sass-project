# E2E — Playwright

Flujos críticos que cruzan servicios: alta de tenant, ingesta de documento, pregunta al
asistente con citas, carga del dashboard.

Corre en su propio perfil, contra el `web` del compose:

```bash
docker compose --profile e2e run --rm e2e
```

El arnés (configuración de Playwright, proyectos, artefactos) lo monta **US-00-05**. Este
directorio existe desde US-00-01 porque el servicio `e2e` monta `./e2e` como volumen.
