# US-02-05 · Base de accesibilidad

**Epic** E02 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-02-03 · **Bloquea a** —

## Historia

Como **usuario que navega con teclado o con lector de pantalla**, quiero **poder usar la
plataforma completa sin ratón**, para **acceder a mis datos igual que cualquier otro usuario**.

## Contexto

`.claude/docs/frontend.md` lo plantea como requisito, no como decoración: focus visible
siempre. `.claude/docs/dataviz.md` añade que el color nunca es el único portador de
significado, y `.claude/docs/chat-ui.md` fija reglas concretas para el chat.

Esta historia establece la base transversal y el arnés que la vigila. Las reglas específicas
de cada superficie —el chat, los gráficos— viven en sus epics, pero heredan de aquí.

## Criterios de aceptación

- **CA-1** · Dado cualquier elemento interactivo, cuando recibe el foco por teclado, entonces
  el indicador de foco es visible y tiene contraste suficiente en tema claro y oscuro.
- **CA-2** · Dada una página de la aplicación, cuando la recorro con teclado, entonces puedo
  alcanzar y activar todo lo interactivo, en un orden que sigue el orden visual.
- **CA-3** · Dado un diálogo o panel modal, cuando se abre, entonces el foco entra, queda
  atrapado dentro, Escape lo cierra y el foco vuelve al control que lo abrió.
- **CA-4** · Dada la estructura de una página, cuando la inspecciona un lector de pantalla,
  entonces existen landmarks (navegación, principal, complementario) y un único `h1`.
- **CA-5** · Dado un campo de formulario, cuando lo inspecciono, entonces tiene etiqueta
  asociada, y su mensaje de error se anuncia y se relaciona con el campo.
- **CA-6** · Dado un elemento que solo comunica algo por color, cuando lo reviso, entonces no
  existe: hay texto, forma o icono acompañando.
- **CA-7** · Dado `prefers-reduced-motion` activo, cuando navego por la aplicación, entonces no
  hay animaciones de entrada, transiciones largas ni efectos de movimiento.
- **CA-8** · Dado un texto sobre su fondo, cuando mido el contraste, entonces cumple el mínimo
  de WCAG AA en ambos temas.
- **CA-9** · Dado un cambio de contenido relevante sin recarga, cuando ocurre, entonces se
  anuncia por una región `aria-live` educada.
- **CA-10** · Dada una comprobación automática de accesibilidad sobre las páginas existentes,
  cuando se ejecuta en la suite, entonces no reporta violaciones.

## Alcance

**Incluye** · Estilos de foco globales, landmarks y jerarquía de encabezados en el shell,
patrón de diálogo accesible reutilizable, patrón de campo de formulario con error anunciado,
respeto global de `prefers-reduced-motion`, arnés de comprobación automática integrado en
`bun test`.

**No incluye** · La accesibilidad específica del chat (`aria-live` de mensajes, Enter/Shift+Enter,
Escape para cancelar): US-05-03. La alternativa en tabla de los gráficos: US-06-05. Auditoría
manual con lector de pantalla real, que se recomienda pero no se automatiza.

## Notas técnicas

- El arnés automático detecta una parte de los problemas, no todos: sirve de red, no de
  certificado. CA-2, CA-3 y CA-6 se verifican con tests de comportamiento, que es donde de
  verdad se rompen.
- El patrón de diálogo se apoya en el componente correspondiente de shadcn/ui, que ya trae
  atrapado de foco y Escape; se edita directamente en `components/ui/` si falta algo, sin
  envolverlo.
- `prefers-reduced-motion` se respeta en la capa de estilos globales, para que ningún
  componente tenga que acordarse.
- Los tests de accesibilidad se ejecutan sobre los componentes en `bun test`, y los recorridos
  de teclado completos en Playwright, donde hay navegador real.
- Objetivo declarado: WCAG 2.2 nivel AA en las superficies construidas.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/components/ui/dialogo.test.tsx` | Foco entra, queda atrapado, Escape cierra y devuelve el foco |
| Componente | `apps/web/src/components/ui/campo.test.tsx` | Etiqueta asociada; el error se anuncia y se relaciona con el campo |
| Componente | `apps/web/tests/a11y/*.test.tsx` | Comprobación automática sin violaciones en las páginas existentes |
| Unitario | `apps/web/src/lib/contraste.test.ts` | Los pares de texto y fondo cumplen AA en ambos temas |
| E2E | `e2e/teclado.spec.ts` | Recorrido completo de una página solo con teclado, en orden visual |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Comprobación automática de accesibilidad integrada en la suite y en verde
- [ ] Recorrido de teclado verificado en E2E
- [ ] Foco visible en ambos temas
- [ ] `prefers-reduced-motion` respetado globalmente
- [ ] `code-reviewer` y revisión de accesibilidad ejecutados
