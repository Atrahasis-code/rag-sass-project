import { expect, test } from "@playwright/test";

// Humo del arnés E2E (US-00-05 · CA-7). No prueba producto: prueba que se puede
// escribir un test de producto. Los flujos reales —alta de tenant, ingesta,
// pregunta con citas, dashboard— llegan con sus epics.

const API_URL = process.env.API_URL ?? "http://api:8000";

test("la aplicación carga en el navegador", async ({ page }) => {
  await page.goto("/");

  await expect(page.getByRole("heading", { name: "Analytics SaaS" })).toBeVisible();
});

test("el navegador llega a la API por la red del compose", async ({ request }) => {
  const respuesta = await request.get(`${API_URL}/health`);

  expect(respuesta.status()).toBe(200);
  const cuerpo = await respuesta.json();
  expect(cuerpo.success).toBe(true);
  expect(cuerpo.data.status).toBe("ok");
});
