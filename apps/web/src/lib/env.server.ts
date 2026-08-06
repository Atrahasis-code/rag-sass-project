import "server-only";

// Configuración de **servidor**. El import de arriba hace que el build falle si
// un Client Component importa este módulo, en vez de descubrirlo cuando el valor
// ya está horneado en el JavaScript que descarga el navegador.
//
// Aquí es donde entran las variables sin prefijo `NEXT_PUBLIC_`: URLs internas
// hoy, credenciales de proveedor cuando lleguen E04 y E05.

export const serverEnv = Object.freeze({
  // Nombre de servicio de la red interna del compose: no resuelve desde el navegador.
  apiUrl: process.env.API_URL ?? "http://api:8000",
});

export type ServerEnv = typeof serverEnv;
