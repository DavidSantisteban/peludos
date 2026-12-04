# 002 · Seguridad y reglas de citas veterinarias - Tareas

- [x] Crear rama `fix-seguridad-reglas-citas` desde `origin/main`.
- [x] Quitar `estado` de `CitaVeterinariaCreate` y `CitaVeterinariaUpdate` y normalizar `_validar_fecha_cita` a UTC en `pet-care-backend/app/schemas/cita_veterinaria.py`.
- [x] Implementar máquina de estados `TRANSICIONES_CITA`, bloqueo de edición/cancelación en citas terminales y validación de disponibilidad de profesional (`409`) en `pet-care-backend/app/routers/citas_veterinarias.py`.
- [x] Crear migración Alembic con índice único parcial `uq_cita_activa_profesional_fecha`.
- [x] Actualizar `fecha.ts`, `cita-nueva.ts`, `agenda.ts` y `profesional.ts` en `pet-care-frontend/` para enviar UTC y presentar hora local.
- [x] Añadir tests de regresión en `test_citas_veterinarias.py`, `test_citas_gestor.py`, `cita-nueva.spec.ts` y `agenda.spec.ts`.
- [x] Correr suite completa backend (`pytest`) y frontend (`ng test --watch=false` + `ng build`).
- [x] Validar criterios de aceptación, actualizar `spec/constitution/roadmap.md` y abrir PR.
