# 001 · Integridad DB y migraciones - Plan

_Implementación alineada con `spec/constitution/tech-stack.md`._

## Triage

- **Tamaño:** grande - toca migraciones Alembic, varios modelos SQLAlchemy y el borrado lógico de `vacunas`.
- **Tests:** suite completa (`pytest` completo + `alembic upgrade/downgrade`) - cambio de schema transversal.

## Enfoque

Corregir el bug de orden en `c1f2a3b4d5e6` para instalaciones nuevas/pruebas y crear una única migración nueva encima del `head` actual (`f7a8b9c0d1e2`) que concentre el endurecimiento de constraints, índices, `DateTime(timezone=True)` y `vacunas.activo`, manteniendo los modelos SQLAlchemy 100% sincronizados.

## Implementación

1. **Corregir migraciones existentes:**
   - `pet-care-backend/alembic/versions/c1f2a3b4d5e6_integridad_carritos_pedidos.py` - ejecutar primero el `UPDATE` (calculando sumas sobre `min(id_detalle_carrito)`), luego el `DELETE` de duplicados; antes de `uq_carrito_activo_por_usuario`, pasar a `abandonado` carritos activos antiguos dejando solo el más reciente por `id_usuario`.
   - `pet-care-backend/alembic/versions/b8c9d0e1f2a3_una_resena_activa_por_pedido.py` - añadir rama `sqlite_where` al índice parcial.
2. **Nueva migración de endurecimiento (`<rev>_endurecer_integridad_y_timezones.py`):**
   - `UNIQUE` en `pedidos.id_carrito` (`uq_pedidos_id_carrito`).
   - `CHECK` constraints en `productos`, `detalle_carrito`, `resenas`, `mascotas`.
   - Índice compuesto `ix_citas_veterinarias_vet_fecha` en `citas_veterinarias (id_veterinaria, fecha_cita)`.
   - `DROP INDEX ix_profesionales_id_usuario` (redundante frente a `uq_profesionales_id_usuario`).
   - `ALTER COLUMN ... TYPE TIMESTAMP WITH TIME ZONE` en `citas_veterinarias`, `recordatorios`, `pedidos`, `resenas`, `mensajes`, `productos`, `carrito_compras` y `vacunas`.
   - `ADD COLUMN activo BOOLEAN NOT NULL DEFAULT true` en `vacunas`.
3. **Sincronizar modelos y CRUD de vacunas:**
   - `pet-care-backend/app/models/{cita_veterinaria,recordatorio,pedido,resena,mensaje,producto,carrito_compra,detalle_carrito,mascota,vacuna,profesional}.py`.
   - `pet-care-backend/app/crud/vacuna.py` y `pet-care-backend/app/routers/vacunas.py` - cambiar `delete_vacuna` a soft-delete (`activo = False`) y filtrar `Vacuna.activo.is_(True)` en consultas.
4. **Tests:**
   - Actualizar `pet-care-backend/tests/test_vacunas.py` y `pet-care-backend/tests/test_soft_delete.py`.
   - Añadir `pet-care-backend/tests/test_integridad_db.py` verificando constraints y deduplicación.

## Decisiones

- **Una sola migración de endurecimiento** - agrupa cambios de schema relacionados para mantener el historial Alembic limpio y reversible con un solo `downgrade`.
- **Conservar `204` o devolver `VacunaResponse` en `DELETE /vacunas/{id}`** - mantener `204 No Content` para no romper `SaludService.borrarVacuna()` en Angular (`pet-care-frontend/src/app/features/salud/salud.service.ts:21`).

## Riesgos y mitigación

- **Fechas naive existentes en DB local/demo:** al convertir a `TIMESTAMPTZ`, PostgreSQL interpreta las fechas existentes según `TimeZone` de la sesión (`UTC` en el contenedor). Documentar `AT TIME ZONE 'UTC'` explícito en la migración.
- **Datos previos que violen nuevos `CHECK` o `UNIQUE(id_carrito)`:** correr una verificación/limpieza previa o re-sembrar en desarrollo con `scripts/demo_seed.py`.
