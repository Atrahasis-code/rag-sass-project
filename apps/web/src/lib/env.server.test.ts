// `server-only` lanza al importarse fuera del bundler de Next.js: esa es
// justamente su función. Para poder probar el módulo hay que neutralizarlo
// antes de importarlo — el import estático no sirve, porque se evalúa antes
// que cualquier `mock`.

import { describe, expect, mock, test } from "bun:test";

mock.module("server-only", () => ({}));

const { serverEnv } = await import("./env.server");

describe("serverEnv", () => {
  test("cae al nombre de servicio interno del compose cuando no hay variable", () => {
    expect(serverEnv.apiUrl).toBe(process.env.API_URL ?? "http://api:8000");
  });

  test("está congelado", () => {
    expect(Object.isFrozen(serverEnv)).toBe(true);
  });

  test("el módulo declara `server-only`, que es lo que rompe el build en cliente", () => {
    const fuente = require("node:fs").readFileSync(
      new URL("./env.server.ts", import.meta.url).pathname,
      "utf8",
    );

    expect(fuente).toMatch(/import\s+["']server-only["']/);
  });
});
