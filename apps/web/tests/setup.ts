// Preload de `bun test`: registra el DOM y neutraliza lo que Next.js da por
// hecho y no existe fuera del navegador.
//
// Va en un preload y no en cada archivo porque los `mock.module` tienen que
// estar puestos **antes** de que el módulo real se importe: hecho dentro de un
// test, el componente ya cargó el `next/navigation` de verdad.
//
// Casi todo lo de aquí es fricción de Next.js, no de Bun: el mismo arnés en
// Vitest o Jest necesita los mismos stubs.

import { afterEach, mock } from "bun:test";
import { GlobalRegistrator } from "@happy-dom/global-registrator";
import { createElement } from "react";

// Registrar el DOM también sustituye `fetch` por el del navegador simulado, que
// aplica política de CORS y resuelve contra la URL del documento. Los tests de
// integración salen hacia `http://api:8000` por la red del compose: eso es
// tráfico de servidor a servidor, no una petición de navegador.
const fetchDelRuntime = globalThis.fetch;

GlobalRegistrator.register();

globalThis.fetch = fetchDelRuntime;

// Import dinámico y no estático: los `import` se elevan al principio del módulo,
// así que Testing Library se cargaría **antes** de registrar el DOM y su
// `screen` quedaría atado a un `document` que todavía no existe.
const { cleanup } = await import("@testing-library/react");

// Sin esto cada `render()` deja su árbol colgando del `document` y el siguiente
// test encuentra los nodos del anterior.
afterEach(cleanup);

// ── next/navigation ─────────────────────────────────────────────────────────
// Fuera de un árbol de App Router, `useRouter()` lanza «invariant expected app
// router to be mounted».

const enrutadorDePrueba = {
  push: mock(() => {}),
  replace: mock(() => {}),
  refresh: mock(() => {}),
  back: mock(() => {}),
  forward: mock(() => {}),
  prefetch: mock(() => {}),
};

mock.module("next/navigation", () => ({
  useRouter: () => enrutadorDePrueba,
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/",
  useParams: () => ({}),
  redirect: mock(() => {}),
  notFound: mock(() => {}),
}));

// ── next/font ───────────────────────────────────────────────────────────────
// El cargador de fuentes descarga y subsetea en tiempo de build; en un test no
// tiene nada que hacer, pero el componente sí espera su `className`.

const fuenteDePrueba = () => ({ className: "", variable: "", style: { fontFamily: "sans-serif" } });

mock.module("next/font/google", () => new Proxy({}, { get: () => fuenteDePrueba }));
mock.module("next/font/local", () => ({ default: fuenteDePrueba }));

// ── next/image ──────────────────────────────────────────────────────────────
// El componente real necesita el optimizador del servidor. Aquí basta con un
// `<img>` que conserve los atributos, para poder afirmar sobre `alt` y `src`.

type PropsDeImagen = { src: string | { src: string }; alt: string } & Record<string, unknown>;

mock.module("next/image", () => ({
  default: ({ src, alt, ...resto }: PropsDeImagen) =>
    createElement("img", { src: typeof src === "string" ? src : src.src, alt, ...resto }),
}));

// ── Recursos que no son JavaScript ──────────────────────────────────────────
// Un componente que importa su CSS o un SVG no puede tumbar la suite por eso.

Bun.plugin({
  name: "recursos-inertes",
  setup(build) {
    build.onLoad({ filter: /\.(css|scss|sass)$/ }, () => ({
      contents: "export default {};",
      loader: "js",
    }));
    build.onLoad({ filter: /\.svg$/ }, () => ({
      // Sirve tanto para `import icono from "./icono.svg"` como para el patrón
      // de importarlo como componente.
      contents: 'export default () => null; export const ReactComponent = () => null;',
      loader: "js",
    }));
  },
});
