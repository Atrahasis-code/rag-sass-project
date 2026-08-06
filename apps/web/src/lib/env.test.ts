// Frontera de configuración servidor / cliente (US-00-02 · CA-6).
//
// El riesgo real no es que `publicEnv` esté mal escrito hoy: es que dentro de
// seis semanas alguien lea una variable privada en un componente y nadie se
// entere hasta que el secreto esté horneado en el bundle público. Por eso el
// test no se limita a este módulo, sino que recorre todo `src/`.
//
// Un guardián que solo reconoce `process.env.NOMBRE` da falsa confianza: la
// notación con corchetes y la desestructuración son igual de idiomáticas. Aquí
// se cubren las tres, y hay tests del propio detector para que se note si deja
// de reconocer alguna.

import { describe, expect, test } from "bun:test";
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

import { PREFIJO_PUBLICO, publicEnv } from "./env";

const RAIZ_FUENTE = join(import.meta.dir, "..");

// Next.js las sustituye en tiempo de compilación y no llevan secretos.
const VARIABLES_NEUTRAS = new Set(["NODE_ENV"]);

const FUENTE = /\.(ts|tsx|js|jsx|mjs)$/;
const ES_TEST = /\.test\.(ts|tsx|js|jsx|mjs)$/;

const ACCESO_CON_PUNTO = /process\.env\??\.([A-Z0-9_]+)/g;
const ACCESO_CON_CORCHETES = /process\.env\??\[\s*["'`]([A-Z0-9_]+)["'`]\s*\]/g;
const DESESTRUCTURACION = /(?:const|let|var)\s*\{([^}]*)\}\s*=\s*process\.env/g;

/** Un comentario que menciona una variable no la lee: no debe dar falso positivo. */
function sinComentarios(contenido: string): string {
  return contenido.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:])\/\/.*$/gm, "$1");
}

export function variablesLeidas(contenido: string): string[] {
  const limpio = sinComentarios(contenido);
  const nombres = [
    ...[...limpio.matchAll(ACCESO_CON_PUNTO)].map((coincidencia) => coincidencia[1]),
    ...[...limpio.matchAll(ACCESO_CON_CORCHETES)].map((coincidencia) => coincidencia[1]),
  ];

  for (const coincidencia of limpio.matchAll(DESESTRUCTURACION)) {
    const desestructuradas = coincidencia[1]
      .split(",")
      .map((pieza) => pieza.split(":")[0].trim())
      .filter(Boolean);
    nombres.push(...desestructuradas);
  }

  return nombres;
}

function esPrivada(variable: string): boolean {
  return !variable.startsWith(PREFIJO_PUBLICO) && !VARIABLES_NEUTRAS.has(variable);
}

function esDeServidor(contenido: string): boolean {
  return /import\s+["']server-only["']/.test(contenido);
}

function archivosFuente(directorio: string): string[] {
  return readdirSync(directorio).flatMap((entrada) => {
    const ruta = join(directorio, entrada);
    if (statSync(ruta).isDirectory()) return archivosFuente(ruta);
    if (!FUENTE.test(entrada) || ES_TEST.test(entrada)) return [];
    return [ruta];
  });
}

describe("el detector de lecturas de entorno", () => {
  test.each([
    ["acceso con punto", "const s = process.env.JWT_SECRET;"],
    ["acceso opcional", "const s = process.env?.JWT_SECRET;"],
    ["acceso con corchetes", 'const s = process.env["JWT_SECRET"];'],
    ["desestructuración", "const { JWT_SECRET } = process.env;"],
    ["desestructuración con alias", "const { JWT_SECRET: clave } = process.env;"],
  ])("reconoce el %s", (_caso, codigo) => {
    expect(variablesLeidas(codigo)).toContain("JWT_SECRET");
  });

  test("no se deja engañar por un comentario que la menciona", () => {
    expect(variablesLeidas("// nunca leas process.env.JWT_SECRET aquí")).toEqual([]);
    expect(variablesLeidas("/* ejemplo: process.env.JWT_SECRET */")).toEqual([]);
  });
});

describe("publicEnv", () => {
  test("solo expone valores derivados de variables públicas", () => {
    const contenido = readFileSync(join(RAIZ_FUENTE, "lib", "env.ts"), "utf8");

    expect(variablesLeidas(contenido).filter(esPrivada)).toEqual([]);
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

      for (const variable of variablesLeidas(contenido).filter(esPrivada)) {
        infracciones.push(`${ruta}: ${variable}`);
      }
    }

    expect(infracciones).toEqual([]);
  });
});
