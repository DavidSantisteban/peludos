# 003 · Concurrencia, precios y ciclo de pedidos

**Estado:** implementado ✅

## Qué hace

Asegura que el checkout y la cancelación de pedidos sean atómicos bajo concurrencia, recalcula precios con el valor vigente del catálogo, registra la fecha real de entrega y exige que un pedido esté `entregado` para poder reseñarlo.

## Por qué

Sin bloqueo del carrito en `POST /pedidos`, un doble clic puede crear dos pedidos del mismo carrito y descontar stock dos veces. Sin bloqueo del pedido al cancelar en `PATCH /pedidos/{id}/estado`, una cancelación concurrente repone el stock dos veces. El carrito congela `precio_unitario` indefinidamente permitiendo comprar con precios viejos, `fecha_entrega` queda siempre en `NULL`, y `POST /resenas` permite reseñar pedidos `pendiente` o `cancelado`.

## Reglas de negocio y alcance

- **Roles afectados:** `cliente`, `profesional`, `gestor`.
- **Invariantes que debe garantizar:**
  - Un carrito solo puede originar un único pedido y descontar su stock una sola vez.
  - Cancelar un pedido solo puede reponer su stock exactamente una vez.
  - Los precios cobrados en carrito y checkout siempre reflejan `producto.precio_venta` vigente al momento de la operación.
  - Al pasar a `entregado`, `pedido.fecha_entrega` se registra automáticamente en UTC.
  - Solo los pedidos en estado `entregado` pueden recibir una reseña vinculada a `id_pedido`.

## Criterios de aceptación

- [x] `POST /pedidos` bloquea `CarritoCompra` con `with_for_update()` y rechaza con `400` un segundo checkout concurrente del mismo carrito (respaldado por `UNIQUE(id_carrito)` de la feature `001`).
- [x] `PATCH /pedidos/{id}/estado` bloquea `Pedido` y los `Producto` involucrados con `with_for_update()`, impidiendo doble reposición de stock en cancelaciones simultáneas.
- [x] Al cambiar `estado_pedido` a `"entregado"`, el backend asigna `pedido.fecha_entrega` en UTC y lo devuelve en `PedidoResponse`.
- [x] Si `producto.precio_venta` cambió después de agregar el ítem al carrito, actualizar cantidad (`POST`/`PATCH` en `/carritos/{id}/detalles`) y confirmar `POST /pedidos` actualizan `precio_unitario` y `subtotal` al precio vigente y calculan `pedido.total` sobre el valor actualizado.
- [x] `POST /resenas` con `id_pedido` rechaza con `400` cualquier pedido cuyo `estado_pedido != "entregado"`.
- [x] Se elimina la función muerta `create_pedido` de `pet-care-backend/app/crud/pedido.py`.
- [x] Tests de regresión en `pytest` prueban actualización de precios, `fecha_entrega`, bloqueo de reseña en pedidos no entregados y consistencia de stock.

## Fuera de alcance

- Regla de mezcla de veterinarias al agregar al carrito y mejoras visuales del carrito/tienda (vive en `005-proxy-api-ux-tienda-salud`).
- Pasarela de pagos externa.
