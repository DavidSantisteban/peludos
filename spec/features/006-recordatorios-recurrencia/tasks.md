# 006 · Recordatorios accionables y recurrencia - Tareas

- [ ] Crear rama `feat-recordatorios-recurrencia` desde `origin/main`.
- [ ] Normalizar validaciones de fechas a UTC en `pet-care-backend/app/schemas/recordatorio.py` y agregar `RecordatorioCompletarResponse`.
- [ ] Implementar `calcular_proxima_fecha` y `completar_recordatorio` (con `with_for_update()`) en `pet-care-backend/app/crud/recordatorio.py`.
- [ ] Exponer `POST /recordatorios/{id_recordatorio}/completar` en `pet-care-backend/app/routers/recordatorios.py`.
- [ ] Actualizar `salud.service.ts`, `recordatorios-section.ts/.html` y `timeline-salud.ts` (UTC, omitir fecha sin cambios en `PATCH`, botón "Completar", mover completados al historial).
- [ ] Añadir tests en `pet-care-backend/tests/test_recordatorios.py` y tests frontend con Vitest.
- [ ] Correr `pytest tests/test_recordatorios.py`, `ng test --watch=false` y `ng build`.
- [ ] Validar criterios de aceptación, actualizar `spec/constitution/roadmap.md` y abrir PR.
