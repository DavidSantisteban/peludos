import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Carrito, DetalleCarrito, Pedido, Producto } from './tienda.models';
/**
 * API de tienda: productos, carrito activo y pedidos.
 * Contratos: app/routers/productos.py, carritos.py, pedidos.py.
 */
@Injectable({ providedIn: 'root' })
export class TiendaService {
  private http = inject(HttpClient);

  /** Contador reactivo de items en el carrito activo (compartido entre Shell y Tienda). */
  readonly cantidadCarrito = signal(0);

  async refrescarCantidad(): Promise<void> {
    const carrito = await this.carritoActivo();
    const detalles = await this.detallesDe(carrito.id_carrito);
    this.cantidadCarrito.set(detalles.reduce((acc, d) => acc + d.cantidad, 0));
  }

  limpiarCantidad(): void {
    this.cantidadCarrito.set(0);
  }

  // ---- catalogo ----
  productos(): Promise<Producto[]> {
    return firstValueFrom(this.http.get<Producto[]>('/productos'));
  }

  // ---- carrito activo (el backend devuelve el existente si ya hay) ----
  /** POST /carritos con body vacio: idempotente, devuelve el activo (o crea). */
  carritoActivo(): Promise<Carrito> {
    return firstValueFrom(this.http.post<Carrito>('/carritos', {}));
  }
  carritos(): Promise<Carrito[]> {
    return firstValueFrom(this.http.get<Carrito[]>('/carritos'));
  }
  detallesDe(idCarrito: number): Promise<DetalleCarrito[]> {
    return firstValueFrom(this.http.get<DetalleCarrito[]>(`/carritos/${idCarrito}/detalles`));
  }
  agregar(idCarrito: number, idProducto: number, cantidad: number): Promise<DetalleCarrito> {
    return firstValueFrom(
      this.http.post<DetalleCarrito>(`/carritos/${idCarrito}/detalles`, {
        id_producto: idProducto,
        cantidad,
      }),
    );
  }
  cambiarCantidad(idCarrito: number, idDetalle: number, cantidad: number): Promise<DetalleCarrito> {
    return firstValueFrom(
      this.http.patch<DetalleCarrito>(`/carritos/${idCarrito}/detalles/${idDetalle}`, {
        cantidad,
      }),
    );
  }
  quitar(idCarrito: number, idDetalle: number): Promise<void> {
    return firstValueFrom(
      this.http.delete<void>(`/carritos/${idCarrito}/detalles/${idDetalle}`),
    );
  }
  abandonar(idCarrito: number): Promise<Carrito> {
    return firstValueFrom(
      this.http.patch<Carrito>(`/carritos/${idCarrito}`, { estado: 'abandonado' }),
    );
  }

  // ---- pedidos ----
  /** Checkout: descuenta stock y cierra el carrito en una transaccion. */
  checkout(idCarrito: number, idVeterinaria: number, direccion: string, metodoPago?: string, notas?: string): Promise<Pedido> {
    return firstValueFrom(
      this.http.post<Pedido>('/pedidos', {
        id_carrito: idCarrito,
        id_veterinaria: idVeterinaria,
        direccion_entrega: direccion,
        ...(metodoPago ? { metodo_pago: metodoPago } : {}),
        ...(notas ? { notas } : {}),
      }),
    );
  }
  pedidos(): Promise<Pedido[]> {
    return firstValueFrom(this.http.get<Pedido[]>('/pedidos'));
  }
  pedido(id: number): Promise<Pedido> {
    return firstValueFrom(this.http.get<Pedido>(`/pedidos/${id}`));
  }
  /** PATCH /pedidos/{id}/estado: el cliente cancela antes de la
   * preparacion o confirma la recepcion de un envio (reglas del backend). */
  cambiarEstadoPedido(id: number, estado: string): Promise<Pedido> {
    return firstValueFrom(
      this.http.patch<Pedido>(`/pedidos/${id}/estado`, { estado_pedido: estado }),
    );
  }
}
