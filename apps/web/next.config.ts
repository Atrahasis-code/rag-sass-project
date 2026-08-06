import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // La imagen de producción copia solo `.next/standalone`: sin node_modules
  // completo, sin fuentes de TypeScript.
  output: "standalone",
  reactStrictMode: true,
  // Sin bloque `env`: esa clave hornea la variable también en el bundle del
  // navegador. `API_URL` es de servidor y ya llega por el entorno del contenedor;
  // lo que el cliente necesita viaja con el prefijo `NEXT_PUBLIC_`.
};

export default nextConfig;
