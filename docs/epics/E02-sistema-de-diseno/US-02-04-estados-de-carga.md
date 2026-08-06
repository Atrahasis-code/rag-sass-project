# US-02-04 · Estados de carga reutilizables

**Epic** E02 · **Prioridad** Must · **Talla** S
**Bloqueada por** US-02-01 · **Bloquea a** US-01-06, US-03-04, US-05-03, US-06-05

## Historia

Como **usuario**, quiero **ver que algo está ocurriendo mientras la IA responde o mi documento
se procesa**, para **no pensar que la aplicación se ha quedado colgada**.

## Contexto

Cubre el requisito no funcional de retroalimentación visual. En este producto las esperas son
largas y frecuentes: vectorizar un PDF y generar una respuesta con RAG no son operaciones
instantáneas. Definir los componentes una vez evita que cada pantalla invente su propio
indicador y que el producto se sienta cosido a mano.

## Criterios de aceptación

- **CA-1** · Dado un contenido que se está cargando, cuando aparece su skeleton, entonces tiene
  el tamaño del contenido final y al llegar los datos no hay salto de layout.
- **CA-2** · Dada una operación en curso disparada por mí, cuando ocurre, entonces veo un
  indicador asociado al control que la disparó, no solo un spinner global.
- **CA-3** · Dado `prefers-reduced-motion` activo, cuando se muestra un indicador de carga,
  entonces no hay animación de pulso ni de giro; se comunica el estado sin movimiento.
- **CA-4** · Dado un lector de pantalla, cuando empieza una carga, entonces se anuncia de forma
  educada, sin interrumpir lo que el usuario esté oyendo.
- **CA-5** · Dada una operación que termina, cuando llegan los datos, entonces el indicador
  desaparece y el foco no se pierde ni salta al inicio de la página.
- **CA-6** · Dada una carga que se alarga más de lo normal, cuando se supera el umbral,
  entonces el mensaje cambia para indicar que sigue en curso, en lugar de girar en silencio.
- **CA-7** · Dada una operación muy breve, cuando termina antes del umbral mínimo, entonces el
  indicador no llega a mostrarse: un parpadeo de spinner es peor que ninguno.
- **CA-8** · Dado el skeleton, cuando lo uso en tema claro y en oscuro, entonces se lee bien en
  ambos, usando los tokens de US-02-01.

## Alcance

**Incluye** · Componente skeleton parametrizable por forma y tamaño, spinner en línea y en
botón, hook para el umbral mínimo y el umbral de "sigue en curso", reglas de uso documentadas,
región `aria-live` para anuncios.

**No incluye** · Los cuatro estados obligatorios de un gráfico (US-06-05). El indicador de
progreso de subida de archivos, que tiene porcentaje real y vive en US-03-01. El cursor de
escritura del chat, que es específico del streaming (US-05-03).

## Notas técnicas

- Componentes en `apps/web/src/components/carga/`. Los consume todo el producto.
- CA-1 es la razón de existir del skeleton frente al spinner: si el skeleton no tiene el
  tamaño final, produce el mismo salto de layout que no poner nada.
- CA-7 se resuelve con un retardo mínimo antes de mostrar (del orden de un par de centenares de
  milisegundos) y una duración mínima una vez mostrado. Sin eso, las respuestas rápidas
  producen un destello.
- Regla de uso, documentada junto a los componentes: **skeleton** cuando se conoce la forma de
  lo que va a llegar (tabla, tarjeta, lista); **spinner** cuando no se conoce o la espera está
  ligada a una acción puntual.
- Animar solo `transform` y `opacity` (`.claude/docs/frontend.md`).
- `prefers-reduced-motion` se respeta en CSS, no comprobándolo en JavaScript en cada
  componente.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/components/carga/skeleton.test.tsx` | Ocupa el mismo espacio que el contenido final |
| Componente | `apps/web/src/components/carga/skeleton.test.tsx` | Con `prefers-reduced-motion` no aplica animación |
| Unitario | `apps/web/src/components/carga/use-carga.test.ts` | Operación breve no llega a mostrar indicador; operación larga sí |
| Unitario | `apps/web/src/components/carga/use-carga.test.ts` | Superado el umbral largo, el mensaje cambia |
| Componente | `apps/web/src/components/carga/spinner.test.tsx` | Anuncio `aria-live` educado; el foco no se pierde al terminar |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Sin salto de layout entre skeleton y contenido
- [ ] Sin destello de indicador en operaciones rápidas
- [ ] `prefers-reduced-motion` respetado
- [ ] Regla de uso skeleton vs spinner documentada junto a los componentes
- [ ] `code-reviewer` y `react-reviewer` ejecutados
