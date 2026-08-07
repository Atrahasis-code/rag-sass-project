import { defineConfig, devices } from "@playwright/test";

// Playwright arranca **contra los servicios del compose**, no contra un servidor
// que se levante él: por eso no hay bloque `webServer`. El servicio `e2e`
// depende de `web` con `condition: service_healthy`, así que cuando esto corre
// la aplicación ya acepta conexiones.
//
// La versión de `@playwright/test` en `package.json` tiene que coincidir con la
// del tag de la imagen en `compose.yaml`: los navegadores vienen horneados en
// ella, y una versión distinta los busca donde no están.

const BASE_URL = process.env.BASE_URL ?? "http://web:3000";

export default defineConfig({
  testDir: ".",
  testMatch: "**/*.spec.ts",
  // Un `.only` olvidado no puede dejar la suite pasando en verde con un test.
  forbidOnly: Boolean(process.env.CI),
  retries: 0,
  workers: 1,
  timeout: 30_000,
  expect: { timeout: 5_000 },
  reporter: [["list"], ["html", { open: "never", outputFolder: "artefactos/informe" }]],
  outputDir: "artefactos/resultados",
  use: {
    baseURL: BASE_URL,
    // Artefactos solo cuando hacen falta: en verde no interesan y ocupan.
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
