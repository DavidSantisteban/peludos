# 001 · Integridad DB y migraciones

**Estado:** implementado ✅

## Qué hace

Corrige defectos estructurales del esquema de PostgreSQL y de las migraciones Alembic para garantizar integridad de datos en carritos, pedidos, citas, vacunas y fechas con zona horaria.

## Por qué

La migración `c1f2a3b4d5e6` hoy borra filas duplicadas de `detalle_carrito` antes de sumar sus cantidades (pérdida de datos) y no limpia carritos activos duplicados antes del índice único. Los timestamps sin zona horaria provocan rechazos en usuarios fuera de UTC, `pedidos.id_carrito` no impide pedidos duplicados a nivel de DB, `vacunas` es la única entidad de salud con borrado físico y faltan constraints `CHECK` básicos.

## Reglas de negocio y alcance

- **Roles afectados:** todos (impacto transversal en persistencia e historial).
- **Invariantes que debe garantizar:**
  - Ninguna migración puede perder cantidades de líneas duplicadas ni fallar por duplicados previos.
  - Un `id_carrito` puede estar asociado a lo sumo a un `Pedido` (`UNIQUE`).
  - Todos los timestamps del dominio guardan zona horaria en UTC (`DateTime(timezone=True)`).
  - Ninguna fila viola `stock >= 0`, `precio_compra >= 0`, `precio_venta >= 0`, `cantidad >= 1`, `calificacion BETWEEN 1 AND 5` ni `peso_kg > 0`.
  - `vacunas` usa soft-delete (`activo = False`) igual que `mascotas`, `medicamentos` y `recordatorios`.

## Criterios de aceptación

- [x] `c1f2a3b4d5e6_integridad_carritos_pedidos.py` ejecuta el `UPDATE` que suma cantidades antes del `DELETE`, y marca como `abandonado` los carritos activos excedentes por usuario antes de crear `uq_carrito_activo_por_usuario`.
- [x] Una migración nueva sobre `f7a8b9c0d1e2` añade `UNIQUE` en `pedidos.id_carrito`, constraints `CHECK` de dominio, índice compuesto `(id_veterinaria, fecha_cita)` en `citas_veterinarias`, columna `vacunas.activo` (`default=True`), elimina el índice redundante `ix_profesionales_id_usuario` y migra columnas `DateTime` a `DateTime(timezone=True)`.
- [x] `b8c9d0e1f2a3_una_resena_activa_por_pedido.py` soporta dialecto SQLite y PostgreSQL de forma consistente.
- [x] `alembic downgrade base` seguido de `alembic upgrade head` ejecuta sin errores en PostgreSQL limpio.
- [x] `DELETE /vacunas/{id}` marca `vacuna.activo = False` en vez de borrar la fila, y `GET /vacunas` solo devuelve vacunas activas.
- [x] Tests de migración e integridad (`pytest`) prueban que la DB rechaza `id_carrito` duplicado en `pedidos`, `stock < 0`, `cantidad < 1` y `calificacion` fuera de `1..5`.

## Fuera de alcance

- Lógica de bloqueo transaccional en endpoints de checkout/cancelación (vive en `003-concurrencia-precios-pedidos`).
- Conversión de fechas en los formularios de Angular (vive en `002-seguridad-reglas-citas` y `006-recordatorios-recurrencia`).
