# US-02-01 · Tokens de tema y paleta única de gráficos

**Epic** E02 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-00-01 · **Bloquea a** US-02-02, US-02-03, US-02-04, US-06-01

## Historia

Como **desarrollador de cualquier pantalla del producto**, quiero **un conjunto de tokens de
color, espaciado y tipografía definidos una vez**, para **no tener que elegir un color cada
vez que construyo un componente**.

## Contexto

`.claude/docs/dataviz.md` es tajante: Recharts y Tremor comparten paleta, definida una vez como
CSS custom properties, y está prohibido pasar colores hex sueltos a un `<Bar fill="#4f8ef7">`
o a un `color="blue"` de Tremor. Ese módulo ya trae los valores de partida en `oklch`.

`.claude/docs/frontend.md` añade la otra mitad: los tokens de color y radio de shadcn/ui salen
de las mismas custom properties, no hardcodeados.

## Criterios de aceptación

- **CA-1** · Dado el tema, cuando inspecciono los estilos globales, entonces existen tokens de
  color de superficie, texto, borde y acento, definidos para claro y oscuro.
- **CA-2** · Dada la paleta de gráficos, cuando la inspecciono, entonces `--chart-1` a
  `--chart-5` más `--chart-positive`, `--chart-negative` y `--chart-neutral` están definidos en
  ambos temas.
- **CA-3** · Dado un componente de Recharts y una tarjeta de Tremor que muestran la misma
  serie, cuando se renderizan en la misma vista, entonces usan el mismo color.
- **CA-4** · Dada una serie identificada, cuando aparece en dos gráficos distintos del
  producto, entonces conserva su color: se asigna por identidad de la serie, no por su posición
  en el array.
- **CA-5** · Dado cualquier componente del repositorio, cuando busco colores hexadecimales
  literales en su código, entonces no hay ninguno fuera del archivo de tokens.
- **CA-6** · Dado el tema oscuro, cuando reviso los colores de gráfico sobre su fondo, entonces
  todos superan el contraste mínimo de 3:1 para elementos gráficos.
- **CA-7** · Dado el tema claro, cuando aplico la misma comprobación, entonces también se
  cumple.
- **CA-8** · Dados los componentes de shadcn/ui instalados, cuando leo sus estilos, entonces
  toman color y radio de las custom properties del tema.
- **CA-9** · Dado un conjunto de más de seis categorías en un gráfico, cuando se pinta,
  entonces las excedentes se agrupan en "otros" en lugar de inventar colores nuevos.

## Alcance

**Incluye** · Archivo de tokens con las custom properties para ambos temas, configuración de
Tailwind apuntando a esos tokens, mapa de color por identidad de serie, utilidad para resolver
el color de una serie, escala de espaciado y tipografía, instalación base de shadcn/ui.

**No incluye** · El conmutador de tema (US-02-02). Componentes de gráfico concretos (E06).
Marca ni identidad visual.

## Notas técnicas

- Los valores de partida están en `.claude/docs/dataviz.md`, en `oklch`. Se copian tal cual
  para el tema claro y se ajusta luminosidad para el oscuro; no se inventa una paleta nueva.
- El mapa de identidad de serie vive en `apps/web/src/lib/chart-colors.ts`: una función
  `colorDeSerie(nombre)` que devuelve la custom property. Es lo que hace posible CA-4, que un
  array indexado no puede garantizar.
- Verde y rojo quedan reservados a bueno/malo. No se usan como categorías arbitrarias.
- Máximo 5-6 categorías con color distinto (CA-9).
- CA-5 y CA-6 se verifican con test, no a ojo: un test que recorre los archivos de estilo
  buscando literales hexadecimales, y otro que calcula el contraste de cada token de gráfico
  contra el fondo de su tema.
- shadcn/ui es código propio copiado al repo: se edita directamente en `components/ui/`, sin
  envolverlo en capas (`.claude/docs/frontend.md`).

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/web/src/lib/chart-colors.test.ts` | La misma serie devuelve el mismo color en llamadas distintas y en orden distinto |
| Unitario | `apps/web/src/lib/chart-colors.test.ts` | Más de seis categorías: las excedentes caen en "otros" |
| Unitario | `apps/web/src/lib/tokens.test.ts` | Todos los tokens de gráfico superan 3:1 de contraste en tema claro y en oscuro |
| Unitario | `apps/web/src/lib/tokens.test.ts` | No hay colores hexadecimales literales fuera del archivo de tokens |
| Componente | `apps/web/src/components/ui/boton.test.tsx` | Un componente de shadcn/ui resuelve color y radio desde las custom properties |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Paleta revisada visualmente en tema claro y oscuro
- [ ] Cero colores hexadecimales fuera del archivo de tokens, verificado por test
- [ ] Contraste ≥3:1 en elementos gráficos, verificado por test
- [ ] `code-reviewer` y `react-reviewer` ejecutados
