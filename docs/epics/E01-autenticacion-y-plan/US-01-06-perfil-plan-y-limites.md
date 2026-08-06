# US-01-06 · Perfil con plan y límites de la cuenta

**Epic** E01 · **Prioridad** Must · **Talla** S
**Bloqueada por** US-01-05, US-02-03 · **Bloquea a** —

## Historia

Como **usuario**, quiero **ver mi plan actual y cuánto me queda de mis límites**, para
**saber si puedo seguir subiendo documentos y preguntando, o si me estoy quedando sin margen**.

## Contexto

El requisito pide visualizar el nivel de plan (gratuito o premium) y los límites de la cuenta:
documentos máximos y consultas mensuales. La aplicación real de esos límites es US-01-07; esta
historia es la superficie que los hace visibles.

Sin pasarela de pago por decisión de alcance: el plan vive en la columna `plan` de `tenants` y
se cambia por semilla. La pantalla enseña el plan vigente, no vende el otro.

## Criterios de aceptación

- **CA-1** · Dado que estoy autenticado, cuando abro mi perfil, entonces veo mi correo, mi plan
  actual y la fecha de alta de la cuenta.
- **CA-2** · Dado mi plan, cuando miro los límites, entonces veo consumo y tope de documentos y
  de consultas del mes en curso, en formato "usado de total".
- **CA-3** · Dado que estoy cerca de un límite, cuando abro el perfil, entonces la barra o
  indicador correspondiente lo señala visualmente **y** con texto — el color no es el único
  portador del significado.
- **CA-4** · Dado que he alcanzado un límite, cuando abro el perfil, entonces se indica de
  forma explícita cuál está agotado y cuándo se reinicia el contador mensual.
- **CA-5** · Dado que los datos del perfil se están cargando, cuando entro en la página,
  entonces veo un skeleton del tamaño final, sin salto de layout al llegar los datos.
- **CA-6** · Dado un fallo al cargar el perfil, cuando ocurre, entonces veo un mensaje
  accionable con opción de reintentar, no una pantalla en blanco.
- **CA-7** · Dado el endpoint de perfil, cuando lo pide el tenant A, entonces jamás devuelve
  datos de consumo del tenant B.
- **CA-8** · Dada la respuesta del endpoint, cuando la inspecciono, entonces no contiene hash
  de contraseña, tokens ni estado interno de autenticación.
- **CA-9** · Dado un móvil, cuando abro el perfil, entonces el contenido es legible y usable sin
  desplazamiento horizontal.

## Alcance

**Incluye** · `GET /me` con datos de usuario, plan y consumo actual; página de perfil; barras
de consumo con estados de carga y error; formato de fechas legible.

**No incluye** · Cambiar de plan desde la interfaz, checkout ni facturación. Editar el perfil
(nombre, avatar, contraseña). Histórico de consumo mes a mes — el dashboard de E06 cubre la
evolución de uso.

## Notas técnicas

- `GET /me` en `apps/api/src/routers/usuarios.py`, con `get_current_tenant` de US-01-05.
- El consumo lo calcula el mismo servicio de cuotas de US-01-07 (`services/cuotas.py`): una
  sola fuente de verdad para lo que se muestra y lo que se aplica. Si se calcula dos veces,
  la pantalla acabará mintiendo respecto al 429.
- Los topes por plan viven en configuración, no incrustados en la plantilla ni en el frontend.
- Página en `apps/web/src/app/(app)/perfil/`. Server Component que hace `await` de `/me`; no
  hace falta caché de cliente para un dato que se lee una vez por visita
  (`.claude/docs/frontend.md`).
- Skeleton y barra de progreso salen de los componentes de US-02-04; no se crean aquí.
- CA-3 es requisito de accesibilidad de `.claude/docs/dataviz.md`: el color nunca es el único
  portador de significado.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Integración | `apps/api/tests/integration/routers/test_me.py` | Devuelve plan, topes y consumo coherentes con el estado real |
| Integración | `apps/api/tests/integration/routers/test_me.py` | La respuesta no expone hashes ni tokens |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | El consumo del tenant A no incluye nada de B |
| Componente | `apps/web/src/app/(app)/perfil/consumo.test.tsx` | Estados: normal, cerca del límite, límite agotado |
| Componente | `apps/web/src/app/(app)/perfil/consumo.test.tsx` | El estado agotado se comunica con texto, no solo con color |
| Componente | `apps/web/src/app/(app)/perfil/pagina.test.tsx` | Estados de carga y de error con reintento |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] El consumo mostrado sale del mismo servicio que aplica las cuotas
- [ ] Los topes por plan viven en configuración
- [ ] Sin salto de layout entre skeleton y contenido
- [ ] Legible en móvil sin desplazamiento horizontal
- [ ] `code-reviewer` ejecutado
- [ ] `security-reviewer` ejecutado — la historia expone datos de tenant y de plan
