# Frontend — Next.js + React + shadcn/ui

Aplica a `apps/web`. Condensado de `rules/react/patterns.md` del pack ECC.

## Frontera servidor / cliente (App Router)

- Los Server Components son el **default**: no viajan al cliente y pueden hacer `await`.
- `"use client"` solo cuando hace falta estado, efectos o handlers de evento.
- Un Client Component no puede importar un Server Component, pero sí recibirlo por `children`.
- Marcar módulos sensibles (cliente de BD, secretos) con `import "server-only"` para que el
  bundler falle si un archivo cliente los importa.

Empujar `"use client"` lo más abajo posible en el árbol. Un `"use client"` en el layout raíz
convierte toda la app en cliente y desperdicia el App Router.

## Dónde vive el estado

1. Un solo componente → `useState`
2. Padre + pocos hijos → subir al ancestro común, pasar por props
3. Ramas distantes, lectura poco frecuente → Context (tema, auth, locale)
4. Actualización frecuente compartida → store externo (Zustand / Jotai)
5. **Datos del servidor → TanStack Query o fetch en RSC. Nunca duplicar en un store cliente.**

Context con valores que cambian a menudo re-renderiza a todos los consumidores. Es el error
de rendimiento más común en React.

## Estado en la URL

Persistir en search params, no en estado local: filtros, orden, paginación, tab activa,
rango de fechas y query de búsqueda. En un producto de analítica, un dashboard filtrado tiene
que poder compartirse por link.

## Datos

| Estrategia | Cuándo |
|---|---|
| `await` en Server Component | Datos por petición, sin caché de cliente |
| TanStack Query | Caché cliente, mutaciones, updates optimistas, polling |
| `fetch` en `useEffect` | Evitar: condiciones de carrera, sin caché, sin retry |

Cargar en paralelo lo independiente. Evitar cascadas padre-hijo de peticiones.

## Suspense y errores

Cada `Suspense` necesita un Error Boundary por encima. Colocar los límites cerca de donde se
consumen los datos, no en la raíz de la ruta: así el contenido aparece progresivamente.

## shadcn/ui

- Es código propio copiado al repo, no una dependencia: **editarlo directamente** en
  `components/ui/` en vez de envolverlo en capas.
- No crear un wrapper por componente "por si acaso". YAGNI.
- Los tokens de color y radio salen de las CSS custom properties del tema, no hardcodeados.

## Anti-plantilla

Cuatro cosas que separan un producto real de una demo de Tailwind:

1. Jerarquía por contraste de escala, no todo del mismo peso.
2. Ritmo intencional en el espaciado, no padding uniforme en todo.
3. Estados de hover, focus y active que se sienten diseñados.
4. Profundidad por capas, superficies o solapamiento.

Focus visible siempre: es requisito de accesibilidad, no decoración.

## Listas

`key` estable entre renders. Nunca el índice en listas que se reordenan, insertan o borran:
el estado de los hijos se engancha a la fila equivocada.

## Bun

Bun es la cadena completa del frontend: gestor de paquetes, ejecutor de scripts y **runner de
tests**. Sin Vitest ni Jest. Una sola herramienta, una sola configuración, un solo binario en
la imagen.

```
bun install          # dependencias
bun run dev          # Next.js en desarrollo
bun test             # unitarios + integración
bun test --coverage  # cobertura, umbral en bunfig.toml
bun test --watch     # modo watch
```

La API es compatible con Jest (`describe`, `test`, `expect`, `mock`, `spyOn`) importada desde
`bun:test`, así que la mayoría de ejemplos de Testing Library se aplican tal cual.

### Setup

`bunfig.toml` en `apps/web/`:

```toml
[test]
preload = ["./tests/setup.ts"]
coverageThreshold = 0.8
```

`tests/setup.ts` registra el DOM y neutraliza lo que Next.js inyecta y no existe fuera del
navegador:

```ts
import { GlobalRegistrator } from "@happy-dom/global-registrator";
GlobalRegistrator.register();
```

En ese mismo preload van los stubs de `next/font`, `next/image` y `next/navigation`
(`useRouter`, `useSearchParams`). Es el punto de fricción real de testear Next.js con
cualquier runner, no algo específico de Bun.

Para importaciones de CSS o SVG dentro de componentes, registrar un plugin con `Bun.plugin()`
en el preload que las resuelva a un módulo vacío.

### Qué NO cubre Bun

- **E2E**: Playwright. Bun no controla un navegador real.
- **Backend**: pytest. `apps/api` es Python.
- **React Server Components asíncronos**: no se testean bien en ningún runner. Cubrirlos por
  E2E, no por unitarios.

## Rendimiento

- Presupuesto: <300 kB JS gzip por página de app.
- Importar dinámicamente lo pesado (librerías de gráficos, editores).
- Animar solo `transform` y `opacity`.
- `width` y `height` explícitos en imágenes para evitar CLS.

Skills: `react-patterns`, `frontend-patterns`, `react-performance`, `nextjs-turbopack`.
