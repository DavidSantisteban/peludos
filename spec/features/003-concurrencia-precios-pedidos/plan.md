# 003 · Concurrencia, precios y ciclo de pedidos - Plan

_Depende de `001-integridad-db-migraciones` (`UNIQUE` en `pedidos.id_carrito` y `DateTime(timezone=True)`)._

## Triage

- **Tamaño:** mediano - lógica transaccional localizada en `carritos`, `pedidos` y `resenas`, sin cambios de migración nuevos.
- **Tests:** locales (`test_carritos.py`, `test_carritos_estado.py`, `test_pedidos*.py`, `test_resenas.py`) - módulos tocados.

## Enfoque

Usar bloqueos pesimistas (`with_for_update()`) ordenando los `id_producto` para evitar deadlocks en transacciones concurrentes, centralizar el cálculo con `producto.precio_venta` vigente y completar el cierre del ciclo (`fecha_entrega` + validación de reseña solo en `entregado`).

## Implementación

1. **Carritos (`pet-care-backend/app/routers/carritos.py` y `app/crud/detalle_carrito.py`):**
   - En `add_detail_to_my_carrito` (líneas 179-180) y `update_detalle` (líneas 68-69): actualizar `detalle.precio_unitario = producto.precio_venta` y recalcular `subtotal = producto.precio_venta * cantidad`.
2. **Pedidos (`pet-care-backend/app/routers/pedidos.py` y `app/crud/pedido.py`):**
   - En `validar_carrito_para_pedido`: cargar `CarritoCompra` con `.with_for_update()`.
   - En `validar_productos_del_carrito`: ordenar `Producto.id_producto` antes del `with_for_update()`, actualizar `detalle.precio_unitario = producto.precio_venta` y `detalle.subtotal = producto.precio_venta * detalle.cantidad` antes de sumar `total`.
   - En `update_pedido_estado`: cargar `Pedido` con `.with_for_update()`.
   - En `reponer_stock_de_pedido`: cargar todos los `Producto` del carrito en una sola consulta ordenada por `id_producto` con `.with_for_update()`.
   - Al asignar `pedido.estado_pedido = "entregado"`, fijar `pedido.fecha_entrega = datetime.now(timezone.utc)`.
   - Capturar `IntegrityError` en `POST /pedidos` devolviendo `400` si el carrito ya fue comprado en paralelo.
   - Eliminar `create_pedido` sin uso en `pet-care-backend/app/crud/pedido.py:38-60`.
3. **Reseñas (`pet-care-backend/app/routers/resenas.py`):**
   - En `validar_pedido_de_usuario` (líneas 40-53): exigir `pedido.estado_pedido == "entregado"`, devolviendo `400 "Solo puedes reseñar pedidos entregados"`.
4. **Tests:**
   - `pet-care-backend/tests/test_pedidos_stock.py`, `test_pedidos.py`, `test_carritos.py`, `test_resenas.py`.

## Decisiones

- **Sincronizar precio vigente automáticamente en checkout** - evita fricción extra de API en esta fase y cierra la vulnerabilidad de precio congelado; en el futuro se puede añadir un `expected_total` opcional si se requiere confirmación explícita del cliente.
- **Ordenar `id_producto` al bloquear con `with_for_update()`** - previene deadlocks cuando dos pedidos o cancelaciones comparten los mismos productos en orden distinto.

## Riesgos y mitigación

- **Tests de reseñas existentes que creaban reseña sobre pedido `pendiente`:** revisar `pet-care-backend/tests/test_resenas.py` y actualizar esos fixtures para completar el ciclo hasta `entregado`, manteniendo un test explícito que pruebe el rechazo en `pendiente`/`cancelado`.
