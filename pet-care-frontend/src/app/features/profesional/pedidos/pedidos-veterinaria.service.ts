import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Pedido } from '../../tienda/tienda.models';

/** Pedidos que despacha el profesional de su veterinaria.
 *  Contrato: app/routers/pedidos.py -> GET /pedidos/mi-veterinaria,
 *  PATCH /pedidos/{id}/estado (403 si el pedido es de otra veterinaria). */
@Injectable({ providedIn: 'root' })
export class PedidosVeterinariaService {
  private http = inject(HttpClient);

  listar(): Promise<Pedido[]> {
    return firstValueFrom(this.http.get<Pedido[]>('/pedidos/mi-veterinaria'));
  }

  cambiarEstado(idPedido: number, estado: string): Promise<Pedido> {
    return firstValueFrom(
      this.http.patch<Pedido>(`/pedidos/${idPedido}/estado`, { estado_pedido: estado }),
    );
  }
}
