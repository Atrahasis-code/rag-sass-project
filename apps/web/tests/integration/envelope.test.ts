// Contrato del sobre de respuesta, visto desde el cliente (US-00-04 · CA-1).
//
// Contra la API **real** del compose, sin mocks de red: el objetivo es detectar
// que el contrato se rompió, y un mock que se actualiza a mano nunca detecta eso
// (`.claude/docs/quality.md`).
//
// Cubre 200, 404 y 405, que es lo que hoy se puede provocar con los endpoints
// publicados. Los casos 401, 403 y 422 se añaden aquí en E01, cuando existan el
// registro y el login: inventar un endpoint que solo sirva para fallar dejaría
// una ruta falsa en producción.

import { describe, expect, test } from "bun:test";

const API = process.env.API_URL ?? "http://api:8000";
const CABECERA_CORRELACION = "x-request-id";
const CLAVES_DEL_SOBRE = ["data", "error", "meta", "success"];

type ErrorDeApi = {
  code: string;
  message: string;
  correlation_id: string | null;
  fields: { field: string; message: string }[] | null;
};

type Sobre<T> = {
  success: boolean;
  data: T | null;
  error: ErrorDeApi | null;
  meta: { total: number; page: number; limit: number } | null;
};

async function pedir<T>(ruta: string, init?: RequestInit) {
  const respuesta = await fetch(`${API}${ruta}`, init);
  return { respuesta, cuerpo: (await respuesta.json()) as Sobre<T> };
}

function clavesDe(cuerpo: object): string[] {
  return Object.keys(cuerpo).sort();
}

describe("sobre de respuesta de la API", () => {
  test("una respuesta con éxito trae las cuatro claves y ningún error", async () => {
    const { respuesta, cuerpo } = await pedir<{ status: string }>("/health");

    expect(respuesta.status).toBe(200);
    expect(clavesDe(cuerpo)).toEqual(CLAVES_DEL_SOBRE);
    expect(cuerpo.success).toBe(true);
    expect(cuerpo.error).toBeNull();
    expect(cuerpo.data?.status).toBe("ok");
  });

  test("una ruta que no existe responde con el mismo sobre", async () => {
    const { respuesta, cuerpo } = await pedir("/no-existe");

    expect(respuesta.status).toBe(404);
    expect(clavesDe(cuerpo)).toEqual(CLAVES_DEL_SOBRE);
    expect(cuerpo.success).toBe(false);
    expect(cuerpo.data).toBeNull();
    expect(cuerpo.error?.code).toBe("no_encontrado");
  });

  test("un método no permitido conserva la cabecera Allow", async () => {
    const { respuesta, cuerpo } = await pedir("/health", { method: "POST" });

    expect(respuesta.status).toBe(405);
    expect(respuesta.headers.get("allow")).toBeTruthy();
    expect(cuerpo.success).toBe(false);
  });

  test("el error trae el identificador con el que buscarlo en el log", async () => {
    const { respuesta, cuerpo } = await pedir("/no-existe");

    const correlacion = cuerpo.error?.correlation_id;
    expect(correlacion).toBeTruthy();
    expect(respuesta.headers.get(CABECERA_CORRELACION)).toBe(correlacion as string);
  });

  test("cada petición recibe su propio identificador", async () => {
    const primera = await fetch(`${API}/health`);
    const segunda = await fetch(`${API}/health`);

    expect(primera.headers.get(CABECERA_CORRELACION)).toBeTruthy();
    expect(primera.headers.get(CABECERA_CORRELACION)).not.toBe(
      segunda.headers.get(CABECERA_CORRELACION),
    );
  });
});
