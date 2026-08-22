# E2E — Playwright

Flujos críticos que cruzan servicios: alta de tenant, ingesta de documento, pregunta al
asistente con citas, carga del dashboard. Hoy solo está el humo del arnés (`humo.spec.ts`);
cada flujo llega con su epic.

```bash
docker compose --profile e2e run --rm e2e
```

Perfil aparte: no se levanta con `docker compose up`, para no arrastrar ~1 GB de navegadores
en cada arranque de desarrollo.

## Cómo está montado

- Corre **contra los servicios del compose**, no contra un servidor que levante Playwright:
  por eso `playwright.config.ts` no tiene bloque `webServer`. El servicio depende de `web`
  con `condition: service_healthy`.
- `BASE_URL` (`http://web:3000`) y `API_URL` (`http://api:8000`) son nombres de la red interna
  del compose; no resuelven desde el host.
- Las dependencias viven en un volumen nombrado y se instalan con `npm ci` al arrancar, porque
  el contenedor es efímero (`run --rm`).
- `CI=true` va fijado en el servicio: aquí no hay bucle de iteración local, toda corrida es la
  real. Es lo que enciende `forbidOnly`, así que un `.only` olvidado hace fallar la suite en
  vez de dejarla en verde habiendo corrido un solo test.
- **La versión de `@playwright/test` tiene que coincidir con el tag de la imagen** en
  `compose.yaml` (`v1.49.1-noble`). Los navegadores vienen horneados en la imagen; una versión
  distinta los busca donde no están. Al subir una, se suben las dos.

## Artefactos

Trazas, capturas y vídeo solo cuando un test falla, en `artefactos/` (ignorado por git):

```bash
docker compose --profile e2e run --rm e2e npx playwright show-report artefactos/informe
```
