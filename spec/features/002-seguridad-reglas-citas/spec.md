# 002 · Seguridad y reglas de citas veterinarias

**Estado:** implementado ✅

## Qué hace

Cierra las brechas de autorización en citas veterinarias, impone transiciones válidas de estado, impide la sobreventa de horarios para un mismo profesional y corrige el desfase horario entre navegador y servidor.

## Por qué

Hoy un cliente puede crear una cita ya `"confirmada"` o `"completada"`, cambiar su propio `estado` mediante `PATCH /citas-veterinarias/{id}` o cancelar citas ya completadas. Dos clientes pueden reservar al mismo veterinario en la misma hora, y las citas del mismo día fallan con `422` en América porque el frontend manda fechas naive locales mientras Docker valida en UTC.

## Reglas de negocio y alcance

- **Roles afectados:** `cliente`, `profesional`, `gestor`.
- **Invariantes que debe garantizar:**
  - Toda cita nueva nace obligatoriamente en estado `"programada"`.
  - El cliente nunca puede escribir el campo `estado` ni cancelar una cita `"completada"` o `"cancelada"`.
  - Transiciones válidas en `PATCH /citas-veterinarias/{id}/estado` (`profesional` asignado o `gestor` de la clínica):
    - `programada` -> `confirmada`, `cancelada`
    - `confirmada` -> `completada`, `cancelada`
    - `completada`, `cancelada` -> ninguna (estados terminales).
  - Un `id_profesional` no puede tener dos citas activas (`programada` o `confirmada`) en la misma franja horaria (duración estándar de 30 minutos o colisión exacta, según decisión en `plan.md`).
  - Todas las fechas de cita se comparan y guardan en UTC con zona horaria.

## Criterios de aceptación

- [x] `POST /citas-veterinarias` ignora o rechaza `estado` en el payload y siempre crea la cita en `"programada"`.
- [x] `PATCH /citas-veterinarias/{id}` rechaza con `400` o `422` si un cliente intenta modificar `estado` o editar una cita ya `"completada"` o `"cancelada"`.
- [x] `DELETE /citas-veterinarias/{id}` rechaza con `400` si la cita ya está `"completada"` o `"cancelada"`.
- [x] `PATCH /citas-veterinarias/{id}/estado` rechaza transiciones inválidas (ej. `cancelada -> completada` o `completada -> programada`) con `400`.
- [x] Crear, reprogramar o reasignar una cita a un profesional que ya tiene otra cita activa en el mismo horario responde `409 Conflict`.
- [x] Un usuario en zona horaria UTC-5 puede agendar y reprogramar una cita para 1 hora en el futuro sin recibir `422 "no puede estar en el pasado"`.
- [x] Tests de regresión en `pytest` y `vitest` cubren todos los casos anteriores.

## Fuera de alcance

- Gestión de horarios laborales personalizados por veterinario o bloqueos de vacaciones.
- Notificaciones por correo o push al reprogramar una cita.
