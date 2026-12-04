# NNN · <Nombre de la feature>

**Estado:** propuesta

## Qué hace

<Descripción clara y breve del comportamiento desde el punto de vista de los roles afectados (`cliente`, `profesional`, `gestor`, `administrador`). Sin detalles de implementación (eso va en `plan.md`).>

## Por qué

<Qué bug, riesgo de seguridad, regla de negocio o problema de UX resuelve, y qué resultado medible cambia.>

## Reglas de negocio y alcance

- **Roles afectados:** <roles y qué puede/no puede hacer cada uno>
- **Invariantes que debe garantizar:** <ej. stock no negativo, sin doble reserva, aislamiento por `id_veterinaria`>

## Criterios de aceptación

_Condiciones verificables con sí/no. Marcar `[x]` al cumplirse con evidencia de test._

- [ ] <Comportamiento observable y comprobable en API y/o UI.>
- [ ] <Caso límite, concurrencia o error HTTP esperado (`400`/`403`/`404`/`409`/`422`).>
- [ ] <Tests de regresión en `pytest` y/o `vitest` pasando.>

## Fuera de alcance

_Lo que esta feature NO incluye. Si se difiere, indicar en qué número del `roadmap.md` vive._

- <Punto diferido o excluido.>
