# 001 · Integridad DB y migraciones - Tareas

- [x] Crear rama `fix-integridad-db-migraciones` desde `origin/main`.
- [x] Corregir orden `UPDATE` -> `DELETE` y deduplicación de carritos activos en `pet-care-backend/alembic/versions/c1f2a3b4d5e6_integridad_carritos_pedidos.py`.
- [x] Añadir soporte `sqlite_where` en `pet-care-backend/alembic/versions/b8c9d0e1f2a3_una_resena_activa_por_pedido.py`.
- [x] Crear migración Alembic con `UNIQUE(pedidos.id_carrito)`, `CHECK` constraints, índice `(id_veterinaria, fecha_cita)`, borrado de `ix_profesionales_id_usuario`, `DateTime(timezone=True)` y `vacunas.activo`.
- [x] Actualizar modelos SQLAlchemy en `pet-care-backend/app/models/` para reflejar exactamente el nuevo esquema.
- [x] Cambiar `pet-care-backend/app/crud/vacuna.py` y `pet-care-backend/app/routers/vacunas.py` a soft-delete manteniendo respuesta `204`.
- [x] Añadir tests en `pet-care-backend/tests/test_integridad_db.py` y actualizar `test_vacunas.py` / `test_soft_delete.py`.
- [x] Verificar `alembic downgrade base && alembic upgrade head` y correr suite completa `pytest`.
- [x] Validar criterios de aceptación en `spec.md`, actualizar `spec/constitution/roadmap.md` y abrir PR.
