// Configuración **pública**: este módulo puede viajar al bundle del navegador.
//
// Next.js sustituye `process.env.NEXT_PUBLIC_*` en tiempo de compilación, así que
// los accesos tienen que ser estáticos: `process.env[nombre]` no funciona en el
// cliente. Por eso aquí se enumeran una a una en vez de leerlas por bucle.
//
// La configuración de servidor vive en `env.server.ts`, marcada con `server-only`.

export const PREFIJO_PUBLICO = "NEXT_PUBLIC_";

export const publicEnv = Object.freeze({
  apiUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
});

export type PublicEnv = typeof publicEnv;
