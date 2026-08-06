# Visualización — Recharts + Tremor

Aplica a cualquier gráfico, KPI o dashboard. La skill built-in `dataviz` cubre el método
general; este módulo fija lo específico del proyecto.

## Un solo sistema de color

Recharts y Tremor **comparten paleta**, definida una vez como CSS custom properties en el
tema. Prohibido pasar colores hex sueltos a un `<Bar fill="#4f8ef7">` o a un `color="blue"`
de Tremor: eso produce dashboards donde la misma serie cambia de color entre tarjetas.

```css
:root {
  --chart-1: oklch(62% 0.19 255);
  --chart-2: oklch(70% 0.15 175);
  --chart-3: oklch(75% 0.16 85);
  --chart-4: oklch(65% 0.20 300);
  --chart-5: oklch(60% 0.18 25);

  --chart-positive: oklch(65% 0.17 150);
  --chart-negative: oklch(60% 0.20 25);
  --chart-neutral:  oklch(70% 0.02 260);
}
```

Reglas:

- Una serie mantiene su color en todo el producto. El color se asigna por **identidad de la
  serie**, no por su posición en el array.
- Máximo 5-6 categorías con color distinto. Por encima, agrupar en "otros".
- Verde/rojo reservados para bueno/malo. No usarlos como categorías arbitrarias.
- Ambos temas (claro y oscuro) revisados: un color que funciona sobre blanco puede
  desaparecer sobre fondo oscuro.

## Elegir la forma

| Pregunta del usuario | Gráfico |
|---|---|
| ¿Cómo evoluciona? | Línea o área |
| ¿Cómo se comparan? | Barras |
| ¿Qué proporción? | Barra apilada al 100% (no tarta salvo 2-3 categorías) |
| ¿Se relacionan? | Dispersión |
| ¿Cuál es el valor actual? | KPI grande con delta y sparkline |
| ¿Dónde está lo denso? | Heatmap |

Tremor para tarjetas de KPI y bloques de dashboard; Recharts cuando hace falta control fino
del gráfico. No mezclar ambos para el mismo tipo de gráfico en la misma vista.

## Ejes y escalas

- Barras: eje Y **siempre desde cero**. Truncarlo exagera diferencias y es engañoso.
- Líneas: se permite recortar el eje si el rango relevante es estrecho, indicándolo.
- Fechas en el eje X con formato legible, no timestamps crudos.
- Unidades en el eje o en el título, nunca solo en el tooltip.

## Estados obligatorios

Todo gráfico implementa los cuatro. Un gráfico que solo contempla el camino feliz vuelve
como bug:

1. **Cargando** — skeleton del tamaño final, para no provocar salto de layout.
2. **Vacío** — mensaje que explica por qué no hay datos y qué hacer.
3. **Error** — con opción de reintentar.
4. **Parcial** — datos incompletos señalados explícitamente.

## Accesibilidad y rendimiento

- El color nunca es el único portador de significado: añadir etiqueta, patrón o forma.
- Contraste mínimo 3:1 para elementos gráficos.
- Alternativa en tabla para lectores de pantalla.
- Importar los gráficos con `dynamic()`: las librerías de charts son pesadas y no deben
  entrar en el bundle inicial.
- Agregar en el servidor. No mandar 100.000 puntos al navegador para dibujar 400 píxeles.

Skills: `dataviz` (built-in), `dashboard-builder`, `design-system`.
