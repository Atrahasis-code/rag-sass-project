# E02 · Sistema de diseño y shell

**Estado** Pendiente · **Historias** 5 · **Depende de** E00

## Objetivo

Que exista una base visual compartida —tokens, tema claro y oscuro, shell responsivo, estados
de carga y accesibilidad— sobre la que documentos, chat y dashboard se construyan sin inventar
cada uno la suya.

## Requisitos de usuario cubiertos

Los tres requisitos no funcionales del enunciado:

- **Diseño responsivo** — usar la plataforma cómodamente en escritorio y en móvil.
- **Retroalimentación visual** — skeletons o spinners mientras la IA responde o un documento
  se vectoriza.
- **Modo oscuro/claro** — cambiar el tema visual según preferencia.

## Alcance

**Incluye**

- Tokens de color, espaciado, radio y tipografía como CSS custom properties
- Paleta de gráficos única compartida por Recharts y Tremor
- Conmutador de tema persistente y sin parpadeo en SSR
- Shell de aplicación: navegación, cabecera y contenido, adaptados a móvil
- Componentes de carga: skeleton y spinner, con reglas de uso
- Base de accesibilidad: foco visible, landmarks, `prefers-reduced-motion`

**No incluye**

- Pantallas de producto: cada una vive en su epic y consume esta base
- Los cuatro estados obligatorios de un gráfico (cargando, vacío, error, parcial): US-06-05,
  porque necesitan un gráfico real contra el que verificarse
- Animaciones de producto más allá de las transiciones del shell
- Marca, logotipo o identidad visual

## Por qué va antes que las pantallas

Si documentos, chat y dashboard se construyen primero, cada uno fija sus propios colores y
espaciados, y el modo oscuro deja de ser un conmutador para convertirse en una auditoría de
toda la aplicación. El mismo argumento aplica a los skeletons: si cada pantalla inventa el
suyo, el producto se siente cosido a mano.

`.claude/docs/dataviz.md` es explícito en el caso de los gráficos: colores hex sueltos
producen dashboards donde la misma serie cambia de color entre tarjetas.

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| [US-02-01](US-02-01-tokens-y-paleta.md) | Tokens de tema y paleta única de gráficos | Must | M | US-00-01 |
| [US-02-02](US-02-02-tema-claro-oscuro.md) | Cambio de tema claro/oscuro sin parpadeo | Must | M | US-02-01 |
| [US-02-03](US-02-03-shell-responsivo.md) | Shell de aplicación responsivo | Must | M | US-02-01 |
| [US-02-04](US-02-04-estados-de-carga.md) | Estados de carga reutilizables | Must | S | US-02-01 |
| [US-02-05](US-02-05-base-de-accesibilidad.md) | Base de accesibilidad | Must | M | US-02-03 |

## Invariantes aplicables

Ninguno de los cinco invariantes de `CLAUDE.md` es específico de este epic: no toca datos de
tenant ni respuestas del asistente. Los umbrales que sí aplican son los de rendimiento y
calidad: **<300 kB JS gzip por página**, contraste mínimo 3:1 en elementos gráficos, cobertura
≥80%.

## Riesgos y bloqueos

| Riesgo | Impacto | Mitigación |
|---|---|---|
| Un color que se lee bien en claro desaparece en oscuro | Gráficos ilegibles para la mitad de los usuarios | US-02-01 exige revisar la paleta en ambos temas, no solo en el de desarrollo |
| El conmutador de tema provoca parpadeo blanco al cargar | Se percibe como bug, no como detalle | US-02-02 lo trata como criterio de aceptación explícito, no como pulido posterior |
| shadcn/ui envuelto en capas propias "por si acaso" | Cada cambio pasa por un wrapper que no aporta nada | `.claude/docs/frontend.md`: es código propio del repo, se edita directamente en `components/ui/` |

## Módulos de referencia

- `.claude/docs/frontend.md` — frontera servidor/cliente, shadcn/ui, anti-plantilla, rendimiento
- `.claude/docs/dataviz.md` — sistema de color único, accesibilidad de gráficos
- Skill `dataviz` (built-in) — método general de color y forma
- Skill `frontend-a11y` — patrones de accesibilidad en React

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] Ninguna pantalla del proyecto necesita definir colores propios
- [ ] Tema claro y oscuro revisados en las dos, incluidos los gráficos
- [ ] Presupuesto de <300 kB JS gzip respetado en las páginas existentes
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` y `react-reviewer` ejecutados
