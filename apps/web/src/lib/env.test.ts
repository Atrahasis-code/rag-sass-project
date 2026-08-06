// Frontera de configuración servidor / cliente (US-00-02 · CA-6).
//
// El riesgo real no es que `publicEnv` esté mal escrito hoy: es que dentro de
// seis semanas alguien lea `process.env.JWT_SECRET` en un componente y nadie se
// entere hasta que el secreto esté horneado en el bundle público. Por eso el
// test no se limita a este módulo, sino que recorre todo `src/`.

import { describe, expect, test } from "bun:test";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

import { PREFIJO_PUBLICO, publicEnv } from "./env";

const RAIZ_FUENTE = join(import.meta.dir, "..");

// Next.js las sustituye en tiempo de compilación y no llevan secretos.
const VARIABLES_NEUTRAS = new Set(["NODE_ENV"]);

function archivosFuente(directorio: string): string[] {
  return readdirSync(directorio).flatMap((entrada) => {
    const ruta = join(directorio, entrada);
    if (statSync(ruta).isDirectory()) return archivosFuente(ruta);
    if (!/\.(ts|tsx)$/.test(entrada) || /\.test\.tsx?$/.test(entrada)) return [];
    return [ruta];
  });
}

function variablesLeidas(contenido: string): string[] {
  return [...contenido.matchAll(/process\.env\.([A-Z0-9_]+)/g)].map((coincidencia) => coincidencia[1]);
}

function esDeServidor(contenido: string): boolean {
  return /import\s+["']server-only["']/.test(contenido);
}

describe("publicEnv", () => {
  test("solo expone valores derivados de variables públicas", () => {
    const contenido = readFileSync(join(RAIZ_FUENTE, "lib", "env.ts"), "utf8");

    for (const variable of variablesLeidas(contenido)) {
      expect(variable.startsWith(PREFIJO_PUBLICO) || VARIABLES_NEUTRAS.has(variable)).toBe(true);
    }
  });

  test("trae un valor utilizable aunque la variable no esté definida", () => {
    expect(publicEnv.apiUrl).toMatch(/^https?:\/\//);
  });

  test("está congelado: nadie le añade un secreto en tiempo de ejecución", () => {
    expect(Object.isFrozen(publicEnv)).toBe(true);
  });
});

describe("frontera servidor / cliente", () => {
  test("ningún módulo sin `server-only` lee variables de entorno privadas", () => {
    const infracciones: string[] = [];

    for (const ruta of archivosFuente(RAIZ_FUENTE)) {
      const contenido = readFileSync(ruta, "utf8");
      if (esDeServidor(contenido)) continue;

      for (const variable of variablesLeidas(contenido)) {
        if (!variable.startsWith(PREFIJO_PUBLICO) && !VARIABLES_NEUTRAS.has(variable)) {
          infracciones.push(`${ruta}: ${variable}`);
        }
      }
    }

    expect(infracciones).toEqual([]);
  });
});
