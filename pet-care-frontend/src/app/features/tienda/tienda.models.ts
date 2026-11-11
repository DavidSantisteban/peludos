/** Producto (schemas/producto.py ProductoResponse). precio_* vienen como
 * string Decimal ("12.50"); se castea con Number para mostrar. */
export interface Producto {
  id_producto: number;
  id_veterinaria: number;
  nombre_producto: string;
  descripcion?: string | null;
  categoria?: string | null;
  precio_compra: string | number;
  precio_venta: string | number;
  stock: number;
  unidad_medida?: string | null;
  imagen_url?: string | null;
  activo?: boolean;
}

/** Carrito (CarritoCompraResponse): un usuario tiene 1 activo a la vez. */
export interface Carrito {
  id_carrito: number;
  id_usuario: number;
  fecha_creacion: string;
  estado: 'activo' | 'comprado' | 'abandonado' | string;
}

/** Linea del carrito (DetalleCarritoResponse). */
export interface DetalleCarrito {
  id_detalle_carrito: number;
  id_carrito: number;
  id_producto: number;
  cantidad: number;
  precio_unitario: string | number;
  subtotal: string | number;
}

/** Pedido (PedidoResponse). */
export interface Pedido {
  id_pedido: number;
  id_usuario: number;
  id_veterinaria: number;
  id_carrito: number;
  fecha_pedido: string;
  total: string | number;
  estado_pedido: 'pendiente' | 'confirmado' | 'procesando' | 'enviado' | 'entregado' | 'cancelado' | string;
  metodo_pago?: string | null;
  direccion_entrega: string;
  notas?: string | null;
  fecha_entrega?: string | null;
}
