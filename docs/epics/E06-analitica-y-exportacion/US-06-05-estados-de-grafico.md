# US-06-05 · Contrato de estados de gráfico

**Epic** E06 · **Prioridad** Must · **Talla** S
**Bloqueada por** US-02-04 · **Bloquea a** US-06-01, US-06-03

## Historia

Como **usuario**, quiero **que un gráfico me diga qué está pasando cuando no puede mostrar
datos**, para **saber si tengo que esperar, si no hay nada que ver o si algo ha fallado**.

## Contexto

`.claude/docs/dataviz.md` es explícito: todo gráfico implementa cuatro estados —cargando, vacío,
error y parcial— y un gráfico que solo contempla el camino feliz vuelve como bug.

Esta historia crea el envoltorio que hace cumplir esa regla por construcción, en vez de
confiar en que cada gráfico se acuerde. Es pequeña, pero bloquea a US-06-01 y US-06-03 porque
ambas la usan.

## Criterios de aceptación

- **CA-1** · Dado un gráfico en carga, cuando se muestra, entonces aparece un skeleton del
  tamaño final y no hay salto de layout al llegar los datos.
- **CA-2** · Dado un gráfico sin datos, cuando se muestra, entonces explica por qué no hay datos
  y qué puede hacer el usuario, en lugar de dibujar ejes vacíos.
- **CA-3** · Dado un fallo al cargar los datos, cuando ocurre, entonces se muestra un mensaje
  accionable con opción de reintentar.
- **CA-4** · Dados datos incompletos, cuando se dibujan, entonces se señala explícitamente que
  son parciales y qué falta.
- **CA-5** · Dado un gráfico envuelto por este componente, cuando no maneja alguno de los cuatro
  estados, entonces el tipo no compila o el test lo detecta.
- **CA-6** · Dado cualquiera de los estados, cuando se muestra, entonces respeta los tokens de
  tema y funciona en claro y en oscuro.
- **CA-7** · Dado un lector de pantalla, cuando el gráfico cambia de estado, entonces el cambio
  se anuncia de forma educada.
- **CA-8** · Dado `prefers-reduced-motion` activo, cuando se muestra el estado de carga,
  entonces no hay animación.
- **CA-9** · Dado un gráfico, cuando se muestra en cualquier estado, entonces conserva el mismo
  espacio en la página: cambiar de estado no reorganiza el dashboard.

## Alcance

**Incluye** · Componente envoltorio de gráfico con los cuatro estados, tipos que obligan a
declararlos, alternativa en tabla como parte del contrato, reserva de espacio constante,
documentación de uso junto al componente.

**No incluye** · Los gráficos concretos (US-06-01, US-06-03). Los skeletons genéricos, que ya
existen en US-02-04 y aquí solo se componen.

## Notas técnicas

- Componente en `apps/web/src/components/grafico/envoltorio.tsx`. Todo gráfico del producto pasa
  por él; ninguno se monta suelto.
- CA-5 es el mecanismo que convierte la regla de `.claude/docs/dataviz.md` en algo que no se
  puede olvidar: el contrato se expresa en el tipo de las props, de modo que un gráfico sin
  estado de error no llega a compilar. Una convención documentada se incumple; un tipo, no.
- El estado parcial (CA-4) es el que más se omite y el que más engaña: una serie a la que le
  faltan días se lee como una caída real si no se señala.
- CA-9 evita el efecto de dashboard que baila mientras cargan sus tarjetas: cada gráfico reserva
  su espacio desde el primer momento.
- El skeleton sale de US-02-04, con el tamaño del gráfico final.
- La alternativa en tabla forma parte del contrato para que ningún gráfico llegue a producción
  sin ella (`.claude/docs/dataviz.md`).

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Componente | `apps/web/src/components/grafico/envoltorio.test.tsx` | Los cuatro estados se renderizan según el estado recibido |
| Componente | `apps/web/src/components/grafico/envoltorio.test.tsx` | Estado vacío explica la causa; estado de error ofrece reintento |
| Componente | `apps/web/src/components/grafico/envoltorio.test.tsx` | Estado parcial señala explícitamente que faltan datos |
| Componente | `apps/web/src/components/grafico/envoltorio.test.tsx` | El espacio ocupado es el mismo en los cuatro estados |
| Componente | `apps/web/src/components/grafico/envoltorio.test.tsx` | Cambio de estado anunciado de forma educada |
| Unitario | `apps/web/src/components/grafico/envoltorio.test.tsx` | Un gráfico sin manejar todos los estados es rechazado por el contrato |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Los cuatro estados son obligatorios por tipo, no por convención
- [ ] Sin salto de layout al cambiar de estado
- [ ] Alternativa en tabla incluida en el contrato
- [ ] Funciona en tema claro y oscuro
- [ ] `code-reviewer` y `react-reviewer` ejecutados
