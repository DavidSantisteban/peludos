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

/** Etiquetas y clase de badge por estado de pedido (espanol neutro). */
export const ESTADOS_PEDIDO: Record<string, { clase: string; label: string }> = {
  pendiente: { clase: 'bg-amber-100 text-amber-700', label: 'Pendiente' },
  confirmado: { clase: 'bg-blue-100 text-blue-700', label: 'Confirmado' },
  procesando: { clase: 'bg-violet-100 text-violet-700', label: 'Procesando' },
  enviado: { clase: 'bg-indigo-100 text-indigo-700', label: 'Enviado' },
  entregado: { clase: 'bg-emerald-100 text-emerald-700', label: 'Entregado' },
  cancelado: { clase: 'bg-slate-200 text-slate-500', label: 'Cancelado' },
};

/** Todas las transiciones del ciclo (las usa el administrador, que
 * supervisa). Espejo de TRANSICIONES_PEDIDO del backend
 * (app/routers/pedidos.py); el backend las revalida siempre. */
export const TRANSICIONES_PEDIDO: Record<string, string[]> = {
  pendiente: ['confirmado', 'cancelado'],
  confirmado: ['procesando', 'cancelado'],
  procesando: ['enviado'],
  enviado: ['entregado'],
  entregado: [],
  cancelado: [],
};

/** Transiciones del cliente sobre su propio pedido: cancelar mientras la
 * veterinaria aun no prepara, y confirmar la recepcion cuando llega.
 * Espejo de TRANSICIONES_CLIENTE del backend. */
export const TRANSICIONES_CLIENTE_PEDIDO: Record<string, string[]> = {
  pendiente: ['cancelado'],
  confirmado: ['cancelado'],
  enviado: ['entregado'],
};

/** Transiciones del despacho del profesional: el ciclo hasta 'enviado'.
 * La entrega no la marca: la cierra el cliente que recibio el paquete.
 * Espejo de TRANSICIONES_PROFESIONAL del backend. */
export const TRANSICIONES_PROFESIONAL_PEDIDO: Record<string, string[]> = {
  pendiente: ['confirmado', 'cancelado'],
  confirmado: ['procesando', 'cancelado'],
  procesando: ['enviado'],
  enviado: [],
  entregado: [],
  cancelado: [],
};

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
