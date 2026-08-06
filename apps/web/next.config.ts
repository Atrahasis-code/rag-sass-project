import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // La imagen de producción copia solo `.next/standalone`: sin node_modules
  // completo, sin fuentes de TypeScript.
  output: "standalone",
  reactStrictMode: true,
  // El contenedor `web` habla con `api` por la red interna del compose.
  env: {
    API_URL: process.env.API_URL ?? "http://api:8000",
  },
};

export default nextConfig;
