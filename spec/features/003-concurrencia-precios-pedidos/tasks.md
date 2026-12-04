# 003 · Concurrencia, precios y ciclo de pedidos - Tareas

- [x] Crear rama `fix-concurrencia-precios-pedidos` desde `origin/main`.
- [x] Actualizar `precio_unitario` y `subtotal` con `producto.precio_venta` vigente en `carritos.py` y `detalle_carrito.py`.
- [x] Añadir `with_for_update()` al carrito en `POST /pedidos`, ordenar bloqueo de productos, sincronizar precios en checkout y manejar `IntegrityError`.
- [x] Añadir `with_for_update()` a `Pedido` y `Producto` en `PATCH /pedidos/{id}/estado` y fijar `fecha_entrega` en UTC al pasar a `"entregado"`.
- [x] Exigir `pedido.estado_pedido == "entregado"` en `pet-care-backend/app/routers/resenas.py`.
- [x] Borrar `create_pedido` sin uso en `pet-care-backend/app/crud/pedido.py`.
- [x] Añadir tests de regresión en `test_carritos.py`, `test_pedidos.py`, `test_pedidos_stock.py` y `test_resenas.py`.
- [x] Ejecutar tests de los módulos tocados (`pytest`).
- [x] Validar criterios de aceptación, actualizar `spec/constitution/roadmap.md` y abrir PR.
