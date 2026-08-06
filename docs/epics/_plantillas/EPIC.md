# E0N · Título del epic

**Estado** Pendiente · **Historias** N · **Depende de** E0X

## Objetivo

Una frase: qué capacidad de producto queda disponible al cerrar el epic. Si no se puede
expresar en una frase, probablemente son dos epics.

## Requisitos de usuario cubiertos

Cita abreviada de los requisitos originales que este epic satisface. Sirve de trazabilidad
inversa: desde el epic se ve qué prometió el enunciado.

- **Nombre del requisito** — texto del requisito original.

## Alcance

**Incluye**

- …

**No incluye**

- … (y a qué epic o historia se difiere)

La lista de exclusiones es la que evita el crecimiento silencioso del epic.

## Historias

| ID | Título | Prioridad | Talla | Bloqueada por |
|---|---|---|---|---|
| US-0N-01 | … | Must | M | — |

## Invariantes aplicables

Cuáles de los cinco invariantes de `CLAUDE.md` toca este epic y cómo se verifica cada uno.
Un invariante listado sin forma de verificarlo no cuenta.

## Riesgos y bloqueos

Decisiones abiertas, dependencias externas y lo que puede descarrilar el epic.

| Riesgo | Impacto | Mitigación |
|---|---|---|

## Módulos de referencia

Rutas planas de `.claude/docs/` a leer antes de implementar. Nunca con arroba: las vuelve
imports *eager* y se inyectan enteras en cada sesión.

- `.claude/docs/….md` — por qué aplica.

## Definición de terminado del epic

- [ ] Todas las historias cerradas
- [ ] E2E del flujo crítico del epic en verde
- [ ] Cobertura ≥80% en lo tocado
- [ ] `code-reviewer` ejecutado sobre el conjunto
- [ ] `security-reviewer` si toca auth, datos de tenant o cuotas
