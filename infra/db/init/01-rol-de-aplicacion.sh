#!/bin/sh
# Crea el rol con el que se conecta la API, antes de que arranque nadie más.
#
# Postgres ejecuta este script una sola vez, al inicializar un volumen vacío. Es
# el sitio correcto porque los roles son del **cluster**, no de una base: creado
# aquí, sirve también para la base de tests. La primera migración lo vuelve a
# crear si falta, que es lo que cubre a quien ya tenía el volumen creado antes de
# que existiera este script.
#
# El rol es deliberadamente sin privilegios de administración: Row Level Security
# no se aplica a un superusuario, así que la API no puede usar `POSTGRES_USER`.
set -eu

: "${APP_DB_USER:?falta APP_DB_USER en el entorno del servicio db}"
: "${APP_DB_PASSWORD:?falta APP_DB_PASSWORD en el entorno del servicio db}"

# Se intenta crear y se captura el duplicado, en vez de comprobar antes y crear
# después. Si el `CREATE ROLE` fallara fuera de un bloque PL/pgSQL, Postgres
# registraría en su log el statement completo — con la contraseña en claro.
# Las variables de psql no se sustituyen dentro de una cadena con comillas de
# dólar, así que los valores viajan por parámetros de sesión y el bloque los lee
# con `current_setting`.
psql -v ON_ERROR_STOP=1 \
     --username "$POSTGRES_USER" \
     --dbname "$POSTGRES_DB" \
     -v rol="$APP_DB_USER" \
     -v clave="$APP_DB_PASSWORD" <<'SQL'
SET app.rol_nuevo = :'rol';
SET app.clave_nueva = :'clave';

DO $$
BEGIN
    EXECUTE format(
        'CREATE ROLE %I LOGIN PASSWORD %L '
        'NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS',
        current_setting('app.rol_nuevo'), current_setting('app.clave_nueva')
    );
EXCEPTION WHEN duplicate_object OR unique_violation THEN
    NULL;
END
$$;

RESET app.clave_nueva;
RESET app.rol_nuevo;
SQL

echo "rol de aplicación listo: $APP_DB_USER"
