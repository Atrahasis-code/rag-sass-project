# US-01-05 · Resolución de tenant y aislamiento

**Epic** E01 · **Prioridad** Must · **Talla** M
**Bloqueada por** US-01-02 · **Bloquea a** US-01-06, US-01-07, y todo endpoint de datos de E03 a E06

## Historia

Como **usuario de la plataforma**, quiero **que mis datos sean invisibles para cualquier otra
cuenta**, para **poder subir información propia sin que otro tenant pueda alcanzarla**.

## Contexto

Invariante 1 de `CLAUDE.md`: toda query y todo filtro vectorial lleva `tenant_id`; una query
sin él es un bug de seguridad, no de estilo. `.claude/docs/backend.md` lo concreta:
`get_current_tenant` es obligatoria en todo endpoint de datos, y un endpoint que toca datos de
negocio sin esa dependencia no pasa revisión.

Esta historia crea esa dependencia y el patrón de test de fuga que heredarán todos los epics
siguientes. Es la historia de seguridad más importante del proyecto: el fallo que evita es el
más caro posible en este producto.

## Criterios de aceptación

- **CA-1** · Dada una petición autenticada, cuando llega a un endpoint de datos, entonces
  `get_current_tenant` resuelve el tenant desde el token, nunca desde un parámetro de la
  petición.
- **CA-2** · Dado un identificador de tenant enviado en la ruta, el cuerpo o una cabecera,
  cuando no coincide con el del token, entonces se ignora: el token manda siempre.
- **CA-3** · Dado un recurso que pertenece al tenant B, cuando el tenant A lo pide por su
  identificador, entonces recibe 403 o 404 según la regla fijada en US-00-04 — nunca los datos.
- **CA-4** · Dado un recurso de otro tenant, cuando el tenant A intenta modificarlo o borrarlo,
  entonces la operación falla y el recurso queda intacto.
- **CA-5** · Dada una petición sin token o con token inválido a un endpoint de datos, entonces
  recibe `401` antes de que se ejecute ninguna consulta.
- **CA-6** · Dado un método del repositorio base, cuando se inspecciona su firma, entonces no
  admite consultar sin `tenant_id`: no es un parámetro opcional.
- **CA-7** · Dada una consulta que devuelve una colección, cuando se ejecuta, entonces lleva
  `LIMIT` y filtra por `tenant_id` en el SQL, no en Python después de recuperar.
- **CA-8** · Dado un endpoint nuevo que toca datos de negocio, cuando se añade sin
  `get_current_tenant`, entonces existe un test que lo detecta y falla.

## Alcance

**Incluye** · Dependencia `get_current_tenant`, integración con el repositorio base de
US-00-03, regla de respuesta ante acceso cruzado, test que recorre las rutas registradas para
detectar endpoints de datos sin la dependencia, fixture reutilizable de dos tenants con datos.

**No incluye** · Roles dentro del tenant. Cambio de tenant activo (un usuario pertenece a uno
solo). Auditoría de accesos.

## Notas técnicas

- `get_current_tenant` en `apps/api/src/core/deps.py`, construida sobre `get_current_user` de
  US-01-02. Devuelve el objeto `Tenant`, no solo el identificador: así el endpoint tiene a mano
  el plan para las cuotas de US-01-07.
- El filtro se aplica en la capa de repositorio, en un sitio, no repetido a mano en cada método
  (`.claude/docs/data.md`).
- RLS de US-00-03 sigue activo como segunda barrera. No exime de escribir el filtro: una sola
  barrera es una barrera sin red.
- CA-8 se implementa recorriendo `app.routes` y comprobando la presencia de la dependencia en
  las rutas marcadas como de datos. Es un test barato que ahorra revisiones manuales durante
  todo el resto del proyecto.
- La fixture `dos_tenants` de US-00-05 es la base: cada epic posterior la usa para su test de
  fuga.

## Tests exigidos

| Tipo | Ubicación | Qué comprueba |
|---|---|---|
| Unitario | `apps/api/tests/unit/core/test_deps.py` | El tenant sale del token; un identificador enviado por el cliente se ignora |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Lectura cruzada devuelve 403/404, nunca datos |
| Fuga entre tenants | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Escritura y borrado cruzados fallan y dejan el recurso intacto |
| Integración | `apps/api/tests/integration/test_cobertura_de_dependencias.py` | Recorre las rutas registradas: ninguna de datos carece de `get_current_tenant` |
| Integración | `apps/api/tests/integration/test_fuga_entre_tenants.py` | Sin token → 401 antes de tocar la base |
| Unitario | `apps/api/tests/unit/repositories/test_base.py` | El repositorio no permite consultar sin `tenant_id` |

## Definición de hecho

- [ ] Tests escritos primero (RED) y ahora en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] El test de cobertura de dependencias pasa y quedará vigilando los endpoints futuros
- [ ] Toda query filtra por `tenant_id` en SQL; toda colección lleva `LIMIT`
- [ ] RLS activo como segunda barrera, no como única
- [ ] `code-reviewer` y `database-reviewer` ejecutados
- [ ] `security-reviewer` ejecutado — la historia define la resolución de tenant
