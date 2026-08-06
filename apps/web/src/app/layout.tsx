import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "Analytics SaaS",
  description: "Plataforma de analítica multi-tenant con asistente de IA",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
};

// Los tokens de tema, la tipografía y el conmutador claro/oscuro son E02. Aquí
// solo el documento mínimo que Next.js exige para servir una página.
export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
