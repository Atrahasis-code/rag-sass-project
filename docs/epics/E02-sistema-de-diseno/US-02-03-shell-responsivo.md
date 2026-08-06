# US-02-03 · Shell de aplicación responsivo

**Epic** E02 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-02-01 · **Bloquea a** US-01-06, US-02-05, US-03-04, US-05-03, US-06-01

## Historia

Como **usuario**, quiero **moverme entre las secciones de la plataforma con la misma comodidad
en el portátil y en el móvil**, para **poder consultar mis datos desde donde esté**.

## Contexto

Cubre el requisito no funcional de diseño responsivo. El shell es el marco que todas las
pantallas de producto rellenan: navegación, cabecera y área de contenido. Definirlo aquí evita
que cada epic invente su propia disposición y que el móvil se resuelva tarde y a parches.

## Criterios de aceptación

- **CA-1** · Dado un escritorio, cuando entro en la aplicación, entonces veo navegación lateral
  persistente, cabecera y contenido, sin desplazamiento horizontal.
- **CA-2** · Dado un móvil, cuando entro, entonces la navegación se colapsa tras un control
  explícito y el contenido ocupa el ancho disponible, sin desplazamiento horizontal.
- **CA-3** · Dada la navegación colapsada, cuando la abro, entonces el foco se mueve dentro de
  ella y Escape la cierra devolviendo el foco al control que la abrió.
- **CA-4** · Dada la sección en la que estoy, cuando miro la navegación, entonces la entrada
  activa se distingue por algo más que el color.
- **CA-5** · Dado cualquier ancho entre 320 px y pantalla ancha, cuando redimensiono, entonces
  no aparecen solapamientos, cortes de texto ni barras horizontales.
- **CA-6** · Dado un control interactivo en móvil, cuando lo pulso, entonces su área táctil es
  suficientemente amplia para no fallar el toque.
- **CA-7** · Dada una tabla ancha dentro del contenido, cuando no cabe, entonces desplaza
  dentro de su propio contenedor y no arrastra la página entera.
- **CA-8** · Dado el shell renderizado, cuando mido el JavaScript de la página, entonces se
  mantiene el presupuesto de <300 kB gzip.
- **CA-9** · Dada la navegación por teclado, cuando tabulo desde el inicio, entonces existe un
  enlace para saltar al contenido principal.

## Alcance

**Incluye** · Layout de la zona autenticada, navegación lateral con su versión colapsable,
cabecera con conmutador de tema y acceso al perfil, área de contenido, contenedor de tabla
desplazable, enlace de salto al contenido, puntos de ruptura documentados.

**No incluye** · El contenido de cada sección. Migas de pan. Búsqueda global. Personalización
del orden de la navegación.

## Notas técnicas

- Layout en `apps/web/src/app/(app)/layout.tsx` como Server Component. Solo la navegación
  colapsable necesita `"use client"`, y se empuja lo más abajo posible: un `"use client"` en el
  layout raíz convierte toda la aplicación en cliente y desperdicia el App Router
  (`.claude/docs/frontend.md`).
- La sección activa se deriva de la ruta, no de estado propio.
- CA-4 aplica la regla de accesibilidad general del proyecto: el color no es el único portador
  de significado. Peso tipográfico, indicador lateral o icono acompañan al color.
- CA-7 es la regla que evita el fallo más común del responsive en productos de analítica: una
  tabla o un gráfico ancho que hace desplazar el `body` entero. El contenedor lleva
  `overflow-x: auto`.
- Anti-plantilla de `.claude/docs/frontend.md`: jerarquía por contraste de escala, ritmo
  intencional en el espaciado, estados de hover/focus/active diseñados, profundidad por capas.
  Es lo que separa esto de una demo de Tailwind.
- Componentes pesados (gráficos, editores) se importan con `dynamic()` para respetar CA-8.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/app/(app)/navegacion.test.tsx` | La entrada activa se deriva de la ruta y se distingue sin depender del color |
| Componente | `apps/web/src/app/(app)/navegacion.test.tsx` | En móvil: abre, atrapa el foco, Escape cierra y devuelve el foco al disparador |
| Componente | `apps/web/src/app/(app)/layout.test.tsx` | El enlace de salto al contenido existe y es el primero en el orden de tabulación |
| E2E | `e2e/responsivo.spec.ts` | A 320 px, tableta y escritorio: sin desplazamiento horizontal del documento |
| E2E | `e2e/responsivo.spec.ts` | Una tabla ancha desplaza dentro de su contenedor, no la página |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Verificado a 320 px, tableta y escritorio
- [ ] `"use client"` empujado lo más abajo posible del árbol
- [ ] Presupuesto de <300 kB JS gzip respetado
- [ ] Focus visible en todos los elementos interactivos del shell
- [ ] `code-reviewer` y `react-reviewer` ejecutados
