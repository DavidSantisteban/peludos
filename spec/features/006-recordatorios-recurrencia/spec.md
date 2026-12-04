# 006 · Recordatorios accionables y recurrencia

**Estado:** implementado ✅

## Qué hace

Convierte los recordatorios de mascotas en una herramienta accionable: permite marcar un recordatorio como completado/notificado, genera automáticamente la siguiente ocurrencia cuando tiene `frecuencia` periódica (`diaria`, `semanal`, `mensual`, `anual`), corrige su manejo de zona horaria en UTC y deja editar metadatos de recordatorios ya vencidos.

## Por qué

Actualmente `frecuencia`, `notificado` y `fecha_notificacion` se almacenan en base de datos sin ningún comportamiento asociado, no existe botón en el frontend para marcar un recordatorio como cumplido y editar el título de un recordatorio vencido falla con `422` porque el front reenvía `fecha_programada` sin cambios y el backend la compara en UTC contra una hora local naive.

## Reglas de negocio y alcance

- **Roles afectados:** `cliente` (dueño de la mascota).
- **Invariantes que debe garantizar:**
  - Solo el dueño de la mascota activa puede completar o editar sus recordatorios.
  - Marcar como completado fija `notificado = True` y `fecha_notificacion = now(UTC)` en la misma transacción.
  - Si `frecuencia` es `diaria`, `semanal`, `mensual` o `anual`, completar el recordatorio crea automáticamente el siguiente recordatorio activo con `notificado = False` y la nueva `fecha_programada` calculada sobre la fecha programada o la fecha actual (la que sea mayor, para no crear ocurrencias ya vencidas).
  - Un recordatorio ya completado (`notificado = True`) no puede completarse dos veces (evita duplicar recurrencias).
  - Editar `titulo`, `descripcion`, `tipo` o `frecuencia` sin cambiar `fecha_programada` funciona incluso si `fecha_programada` ya venció.

## Criterios de aceptación

- [x] Existe `POST /recordatorios/{id_recordatorio}/completar` que responde `200` con el recordatorio completado y, cuando aplica recurrencia, el `siguiente_recordatorio` creado.
- [x] Llamar a `POST /recordatorios/{id}/completar` sobre un recordatorio ya marcado `notificado = True` responde `400`.
- [x] El cálculo de recurrencia avanza correctamente: `diaria` (+1 día), `semanal` (+7 días), `mensual` (mismo día del mes siguiente ajustando fin de mes, ej. 31 ene -> 28/29 feb), `anual` (+1 año ajustando 29 feb -> 28 feb).
- [x] `POST /recordatorios` y `PATCH /recordatorios/{id}` validan `fecha_programada` y `fecha_notificacion` en UTC (`DateTime(timezone=True)`).
- [x] En `recordatorios-section.ts`, `fecha_programada` se envía en ISO UTC y se omite en `PATCH` si el usuario no la modificó, permitiendo editar metadatos de recordatorios vencidos.
- [x] En `recordatorios-section.html`, cada recordatorio pendiente tiene botón "Completar" que actualiza la lista y notifica a `TimelineSalud`.
- [x] Tests en `pytest` y `vitest` cubren recurrencia (incluyendo fin de mes y año bisiesto), doble completado (`400`), edición de recordatorio vencido y zona horaria UTC-5.

## Fuera de alcance

- Envío de notificaciones push, SMS o correo electrónico en segundo plano (requiere worker/cola y proveedor externo).
