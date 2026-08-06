# US-06-03 · Perfilado de CSV y gráfico automático

**Epic** E06 · **Prioridad** Should · **Talla** L
**Bloqueada por** US-04-02, US-06-05 · **Bloquea a** —

## Historia

Como **usuario que sube una tabla de datos**, quiero **ver un gráfico útil de ese CSV sin
tener que configurar nada**, para **entender de un vistazo qué contiene el archivo que acabo de
subir**.

## Contexto

El requisito pide un gráfico **básico** generado automáticamente a partir de las columnas
principales. No un constructor de gráficos: eso es otro producto, y queda fuera del alcance del
epic.

US-04-02 ya guarda el perfilado de columnas —nombres, tipos inferidos, nulos, cardinalidad—
como metadato del documento, precisamente para que esta historia no tenga que volver a leer el
fichero.

La regla de elección de forma está en `.claude/docs/dataviz.md` y se aplica tal cual: la
pregunta que responde el gráfico determina su forma.

## Criterios de aceptación

- **CA-1** · Dado un CSV procesado, cuando abro su detalle, entonces veo un gráfico generado
  automáticamente a partir de sus columnas principales.
- **CA-2** · Dado un CSV con una columna temporal y una numérica, cuando se sugiere el gráfico,
  entonces se elige una línea o área, según la regla de forma de `.claude/docs/dataviz.md`.
- **CA-3** · Dado un CSV con una columna categórica y una numérica, cuando se sugiere, entonces
  se eligen barras con el eje Y desde cero.
- **CA-4** · Dado un CSV con más de seis categorías, cuando se dibuja, entonces las menos
  relevantes se agrupan en "otros" en lugar de generar colores nuevos.
- **CA-5** · Dado un CSV cuyas columnas no permiten una sugerencia con confianza suficiente,
  cuando se procesa, entonces se muestra explícitamente que no se pudo sugerir un gráfico, en
  vez de dibujar algo sin sentido.
- **CA-6** · Dado el gráfico sugerido, cuando lo veo, entonces se indica qué columnas se usaron
  y por qué se eligió esa forma.
- **CA-7** · Dado un CSV con muchas filas, cuando se dibuja, entonces los datos se agregan en el
  servidor y no se envían todos los puntos al navegador.
- **CA-8** · Dado el gráfico, cuando implemento sus estados, entonces cubre cargando, vacío,
  error y parcial, según el contrato de US-06-05.
- **CA-9** · Dado un CSV con valores nulos o filas mal formadas, cuando se dibuja, entonces se
  señala como datos parciales en lugar de ocultarlo.
- **CA-10** · Dado el gráfico de un documento del tenant A, cuando el tenant B pide sus datos,
  entonces recibe 403 o 404, nunca el contenido.
- **CA-11** · Dado un lector de pantalla, cuando llega al gráfico, entonces dispone de la
  alternativa en tabla.
- **CA-12** · Dado el gráfico, cuando usa colores, entonces salen de la paleta de US-02-01.

## Alcance

**Incluye** · Heurística de sugerencia a partir del perfilado de columnas, umbral de confianza y
estado de "no se pudo sugerir", endpoint de datos agregados del CSV, gráfico en la vista de
detalle del documento, explicación de la elección, alternativa en tabla.

**No incluye** · Elegir o cambiar el gráfico manualmente. Varios gráficos por CSV. Transformar o
limpiar los datos. Combinar columnas de varios documentos.

## Notas técnicas

- La heurística vive en el servidor, en `services/sugerencia_grafico.py`, y consume el perfilado
  que US-04-02 guardó. Ponerla en el cliente obligaría a enviarle el CSV entero.
- Regla de elección, tomada de `.claude/docs/dataviz.md`:

  | Columnas detectadas | Gráfico |
  |---|---|
  | Temporal + numérica | Línea o área |
  | Categórica + numérica | Barras, eje desde cero |
  | Categórica con pocas categorías + proporción | Barra apilada al 100% |
  | Dos numéricas | Dispersión |

- CA-5 es la parte que evita el peor resultado posible: un gráfico plausible construido sobre
  columnas que no se relacionan da una impresión falsa de análisis, y eso es peor que no ofrecer
  nada. Si ninguna combinación supera el umbral, se dice.
- CA-6 conecta con lo anterior: mostrar la razón permite al usuario juzgar si la sugerencia tiene
  sentido para su archivo.
- La agregación de CA-7 ocurre en la consulta, no en el navegador. Si el CSV tiene cien mil
  filas, el endpoint devuelve los puntos ya agregados.
- Colores por identidad de serie con la utilidad de US-02-01; máximo 5-6 categorías distintas.
- El gráfico se importa con `dynamic()`.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/services/test_sugerencia_grafico.py` | Temporal + numérica → línea; categórica + numérica → barras |
| Unitario | `apps/api/tests/unit/services/test_sugerencia_grafico.py` | Columnas ambiguas por debajo del umbral → sin sugerencia |
| Unitario | `apps/api/tests/unit/services/test_sugerencia_grafico.py` | Más de seis categorías → agrupación en "otros" |
| Integración | `apps/api/tests/integration/routers/test_csv_grafico.py` | Los datos llegan agregados desde el servidor |
| Integración | `apps/api/tests/integration/routers/test_csv_grafico.py` | Filas mal formadas → se marca como datos parciales |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El tenant B no obtiene los datos del CSV del A |
| Componente | `apps/web/src/app/(app)/documentos/grafico-csv.test.tsx` | Los cuatro estados; alternativa en tabla; sin colores propios |
| Componente | `apps/web/src/app/(app)/documentos/grafico-csv.test.tsx` | Estado "no se pudo sugerir" con explicación |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] Ningún gráfico dibujado sin superar el umbral de confianza
- [ ] Datos agregados en el servidor
- [ ] Los cuatro estados implementados
- [ ] Colores tomados de la paleta de US-02-01
- [ ] Alternativa en tabla disponible
- [ ] `code-reviewer` y `react-reviewer` ejecutados
