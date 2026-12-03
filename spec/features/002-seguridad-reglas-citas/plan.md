# 002 · Seguridad y reglas de citas veterinarias - Plan

_Depende de `001-integridad-db-migraciones` para columnas `DateTime(timezone=True)`._

## Triage

- **Tamaño:** grande - cambia schemas, lógica de estados, validación de solapamiento con índice en DB y envío de fechas en Angular.
- **Tests:** suite completa (`pytest` + `ng test` + `ng build`) - toca migración y flujo core de citas en backend y frontend.

## Enfoque

Aplicar el mismo patrón de máquina de estados que ya usa `app/routers/pedidos.py`, añadir una validación de colisión de agenda por profesional respaldada por índice único parcial en PostgreSQL y estandarizar el intercambio de fechas a ISO-8601 en UTC entre Angular y FastAPI.

## Implementación

1. **Base de datos / migración:**
   - Crear migración con índice único parcial `uq_cita_activa_profesional_fecha` sobre `citas_veterinarias (id_profesional, fecha_cita)` `WHERE estado IN ('programada', 'confirmada')`.
2. **Backend (schemas, crud, routers):**
   - `pet-care-backend/app/schemas/cita_veterinaria.py`:
     - Quitar `estado` de `CitaVeterinariaCreate` (fijarlo en `CitaVeterinariaResponse` solamente).
     - En `CitaVeterinariaUpdate`, usar `extra="forbid"` o eliminar `estado` del schema de edición general.
     - En `_ahora_para` / `_validar_fecha_cita`, normalizar fechas con zona horaria a `timezone.utc` (rechazar o asumir UTC explícito si viene naive) y comparar contra `datetime.now(timezone.utc)`.
   - `pet-care-backend/app/routers/citas_veterinarias.py`:
     - Definir `TRANSICIONES_CITA` y validarlas en `update_cita_estado` (`PATCH /{id}/estado`).
     - Bloquear edición y `DELETE /{id}` si `cita.estado in ("completada", "cancelada")`.
     - Crear helper `validar_disponibilidad_profesional(db, id_profesional, fecha_cita, excluir_id_cita=None)` con ventana configurable (30 min por defecto) y capturar `IntegrityError` -> `409 Conflict`.
3. **Frontend (Angular):**
   - `pet-care-frontend/src/app/features/citas/fecha.ts` - separar `toDatetimeLocal(d)` (para el valor visual del `<input type="datetime-local">`) de `toUtcIso(localValue)` (`new Date(localValue).toISOString()` para enviar al backend).
   - `pet-care-frontend/src/app/features/citas/cita-nueva.ts` y `pet-care-frontend/src/app/features/gestor/agenda/agenda.ts` - enviar ISO UTC al crear/reprogramar y formatear fechas recibidas en hora local del navegador.
   - `pet-care-frontend/src/app/features/profesional/profesional.ts` y `agenda.ts` - reemplazar `iso.slice(0, 16)` por formateo `Date` en hora local.
4. **Tests:**
   - `pet-care-backend/tests/test_citas_veterinarias.py` y `test_citas_gestor.py` - pruebas de estado bloqueado para cliente, máquina de estados, conflicto `409`, cancelación de cita completada y fechas con offset UTC-5.
   - `pet-care-frontend/src/app/features/citas/cita-nueva.spec.ts` y `gestor/agenda/agenda.spec.ts`.

## Decisiones

- **Ventana de 30 minutos + índice único parcial en `(id_profesional, fecha_cita)`** - evita solapamientos cercanos en lógica de aplicación y garantiza atomicidad ante reservas simultáneas al mismo minuto sin requerir extensiones de PostgreSQL (`btree_gist`).
- **ISO UTC en la red, hora local solo en presentación** - elimina la dependencia de la zona horaria del contenedor Docker.

## Riesgos y mitigación

- **Tests existentes que mandan `estado` al crear cita o fechas naive:** revisar `test_citas_veterinarias.py` y `test_citas_gestor.py` para alinear fixtures con las nuevas reglas estrictas.
