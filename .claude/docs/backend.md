# Backend — FastAPI

Aplica a `apps/api`. Condensado de las reglas FastAPI del pack ECC + convenciones del proyecto.

## Estructura

- Construcción de la app en `create_app()`. Nada de estado global en import time.
- Routers finos: validan entrada, delegan y devuelven. La lógica vive en servicios.
- Schemas separados por propósito: `XCreate`, `XUpdate`, `XResponse`. No reutilizar uno solo.
- Sesión de BD y auth siempre por dependencia, nunca instanciadas dentro del handler.

```
apps/api/
├── main.py              # create_app()
├── core/                # config, seguridad, deps compartidas
├── routers/             # HTTP: rutas finas
├── services/            # lógica de negocio
├── repositories/        # acceso a datos
├── schemas/             # Pydantic
└── models/              # SQLAlchemy
```

## Async

- `async def` en todo endpoint que haga I/O.
- Cliente de BD y HTTP asíncronos desde endpoints async.
- **Prohibido** desde una ruta async: `requests`, sesión SQLAlchemy síncrona, lectura de
  ficheros bloqueante. Si algo es bloqueante inevitablemente, va a `run_in_threadpool`.
- El embedding y la llamada al LLM son I/O: async y con timeout explícito.

## Inyección de dependencias

```python
@router.get("/datasets/{dataset_id}")
async def get_dataset(
    dataset_id: str,
    db: AsyncSession = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
) -> ApiResponse[DatasetResponse]:
    ...
```

`get_current_tenant` es obligatoria en todo endpoint de datos. Un endpoint que toca datos de
negocio sin esa dependencia no pasa revisión.

## Schemas

- Nunca exponer en un response model: contraseñas, hashes, tokens de acceso o refresco,
  claves de API, estado interno de auth.
- `response_model` en todo endpoint que devuelva datos de aplicación.
- Validación por constraints de Pydantic antes que validación escrita a mano.
- Envolver siempre en el sobre uniforme: `{ success, data, error, meta }`.

## Errores

- Excepciones de dominio propias, traducidas a HTTP en un `exception_handler` central.
- El cliente recibe mensaje accionable; el detalle técnico va al log del servidor.
- Nunca devolver el `str(e)` crudo de una excepción de BD o del proveedor de LLM: filtra
  esquema interno y a veces credenciales.

## Seguridad

- CORS por entorno. Nunca wildcard combinado con credenciales.
- Validar del JWT: expiración, issuer, audience **y algoritmo**.
- Rate limiting en auth, en escritura y **en el endpoint de chat** (es el más caro).
- Redactar de los logs: credenciales, cookies, cabeceras de autorización, tokens.

## Tests

- Sobrescribir la dependencia exacta usada en `Depends`.
- Limpiar `app.dependency_overrides` al terminar cada test.
- Cliente de test asíncrono para app asíncrona.
- Todo endpoint con datos de tenant necesita un test de fuga: tenant A no ve datos de B.

Skill relacionada: `fastapi-patterns`, `backend-patterns`, `api-design`.
