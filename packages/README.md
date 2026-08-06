# packages

Código compartido entre `apps/web` y otros paquetes de TypeScript: tipos del sobre de
respuesta, clientes de API, utilidades.

Los tests van **junto al fuente** (`*.test.ts`) y los ejecuta `bun test` desde el contenedor
`web`. Vacío hasta que una historia necesite compartir algo de verdad: un paquete creado
"por si acaso" es una dependencia que mantener sin nadie que la use.
