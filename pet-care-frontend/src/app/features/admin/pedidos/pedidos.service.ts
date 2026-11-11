import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Pedido } from '../../tienda/tienda.models';

/** Supervision global de pedidos (solo admin).
 *  Contrato: app/routers/pedidos.py -> GET /pedidos/todos (403 no-admin),
 *  PATCH /pedidos/{id}/estado. */
@Injectable({ providedIn: 'root' })
export class AdminPedidosService {
  private http = inject(HttpClient);

  listar(): Promise<Pedido[]> {
    return firstValueFrom(this.http.get<Pedido[]>('/pedidos/todos'));
  }

  cambiarEstado(idPedido: number, estado: string): Promise<Pedido> {
    return firstValueFrom(
      this.http.patch<Pedido>(`/pedidos/${idPedido}/estado`, { estado_pedido: estado }),
    );
  }
}
