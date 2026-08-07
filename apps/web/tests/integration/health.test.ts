// Humo del arnés de integración frontend ↔ API (US-00-05 · CA-6).
//
// Sale del contenedor `web` hacia `http://api:8000` por la red interna del
// compose, sin mocks de red: lo que se prueba es que el contrato sigue en pie,
// y un mock que se actualiza a mano nunca detecta que se rompió.

import { describe, expect, test } from "bun:test";

const API = process.env.API_URL ?? "http://api:8000";

type Salud = {
  status: "ok" | "degraded";
  checks: { database: "ok" | "down"; redis: "ok" | "down" };
};

describe("arnés de integración contra la API real", () => {
  test("alcanza /health por la red del compose", async () => {
    const respuesta = await fetch(`${API}/health`);

    expect(respuesta.status).toBe(200);
  });

  test("la respuesta viene con el sobre uniforme y el estado real", async () => {
    const respuesta = await fetch(`${API}/health`);
    const cuerpo = (await respuesta.json()) as { success: boolean; data: Salud | null };

    expect(cuerpo.success).toBe(true);
    expect(cuerpo.data?.status).toBe("ok");
    // Postgres y Redis de verdad, no dobles: si el compose está a medias, aquí
    // se ve.
    expect(cuerpo.data?.checks).toEqual({ database: "ok", redis: "ok" });
  });
});
