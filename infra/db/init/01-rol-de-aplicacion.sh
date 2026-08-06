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

psql -v ON_ERROR_STOP=1 \
     --username "$POSTGRES_USER" \
     --dbname "$POSTGRES_DB" \
     -v rol="$APP_DB_USER" \
     -v clave="$APP_DB_PASSWORD" <<'SQL'
SELECT format(
    'CREATE ROLE %I LOGIN PASSWORD %L NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS',
    :'rol', :'clave'
) AS sentencia
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'rol')
\gexec
SQL

echo "rol de aplicación listo: $APP_DB_USER"
