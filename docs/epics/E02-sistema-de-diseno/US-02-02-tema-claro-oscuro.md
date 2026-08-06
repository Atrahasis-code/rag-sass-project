# US-02-02 · Cambio de tema claro/oscuro sin parpadeo

**Epic** E02 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-02-01 · **Bloquea a** —

## Historia

Como **usuario**, quiero **cambiar entre tema claro y oscuro y que se recuerde**, para
**usar la plataforma con la apariencia que prefiero, también de noche**.

## Contexto

Cubre el requisito no funcional de modo oscuro/claro. El punto difícil no es el conmutador:
es que en la primera carga el servidor no sabe qué tema quiere el usuario, y si se resuelve en
un efecto de cliente aparece un destello del tema equivocado. Ese destello se percibe como un
bug, así que es criterio de aceptación y no pulido posterior.

## Criterios de aceptación

- **CA-1** · Dado que nunca he elegido tema, cuando abro la aplicación, entonces se usa la
  preferencia del sistema operativo.
- **CA-2** · Dado que elijo un tema, cuando recargo la página, entonces se conserva mi
  elección aunque el sistema prefiera el contrario.
- **CA-3** · Dada la primera carga con tema oscuro guardado, cuando la página aparece, entonces
  **no** hay destello de tema claro en ningún momento.
- **CA-4** · Dado que cambio de tema, cuando se aplica, entonces todos los colores cambian a la
  vez, sin componentes que se queden con el tema anterior.
- **CA-5** · Dado un gráfico visible, cuando cambio de tema, entonces sus colores cambian con
  el resto y siguen cumpliendo el contraste mínimo.
- **CA-6** · Dado el conmutador, cuando lo uso solo con teclado, entonces es alcanzable, tiene
  foco visible y se activa con Enter o Espacio.
- **CA-7** · Dado un lector de pantalla, cuando llega al conmutador, entonces anuncia su estado
  actual y qué hace.
- **CA-8** · Dado `prefers-reduced-motion` activo, cuando cambio de tema, entonces no hay
  transición animada de color.
- **CA-9** · Dado que cambio el tema del sistema mientras la aplicación está abierta y yo no he
  elegido nada, entonces la aplicación sigue al sistema en caliente.

## Alcance

**Incluye** · Proveedor de tema, script de inicialización previo a la hidratación, persistencia
de la elección, conmutador accesible en el shell, reacción al cambio del sistema.

**No incluye** · Temas adicionales más allá de claro y oscuro. Tema por tenant. Alto contraste
como modo aparte.

## Notas técnicas

- El tema se aplica poniendo un atributo en el elemento raíz. Para evitar el destello de CA-3,
  un script mínimo y bloqueante en el `<head>` lee la preferencia guardada y fija el atributo
  **antes** del primer pintado. Es la única vía: cualquier solución basada en `useEffect` corre
  después de pintar, que es justo lo que produce el destello.
- Persistencia en `localStorage` con una cookie espejo si se quiere que el servidor la conozca.
  Aquí no hay dato sensible, así que `localStorage` basta.
- El proveedor es Client Component, pero se coloca lo más abajo posible del árbol; no se
  convierte el layout raíz entero en cliente (`.claude/docs/frontend.md`).
- CA-9 se resuelve escuchando `matchMedia('(prefers-color-scheme: dark)')` **solo** mientras no
  haya elección explícita del usuario.
- Los colores no se recalculan en JavaScript: cambian solos porque los componentes usan las
  custom properties de US-02-01. Si algún componente necesita lógica para cambiar de color, es
  que no está usando los tokens.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/components/tema/proveedor.test.tsx` | Sin elección previa sigue al sistema; con elección la respeta |
| Componente | `apps/web/src/components/tema/proveedor.test.tsx` | Cambio del sistema en caliente solo afecta si no hay elección explícita |
| Componente | `apps/web/src/components/tema/conmutador.test.tsx` | Alcanzable por teclado, con estado anunciado para lector de pantalla |
| Componente | `apps/web/src/components/tema/conmutador.test.tsx` | Con `prefers-reduced-motion` no aplica transición |
| E2E | `e2e/tema.spec.ts` | Recarga con tema oscuro guardado: no se detecta pintado en claro antes del contenido |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Sin destello de tema en la primera carga, verificado por E2E
- [ ] El proveedor no convierte el layout raíz en Client Component
- [ ] Conmutador accesible por teclado y anunciado correctamente
- [ ] `code-reviewer`, `react-reviewer` y revisión de accesibilidad ejecutados
