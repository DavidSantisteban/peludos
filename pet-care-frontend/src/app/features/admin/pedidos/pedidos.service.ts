import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Pedido } from '../../tienda/tienda.models';

/** Supervision global de pedidos (solo admin, read-only).
 *  Contrato: app/routers/pedidos.py -> GET /pedidos/todos (403 no-admin).
 *  El estado lo cambia la clinica: el admin no despacha (403 desde F3). */
@Injectable({ providedIn: 'root' })
export class AdminPedidosService {
  private http = inject(HttpClient);

  listar(): Promise<Pedido[]> {
    return firstValueFrom(this.http.get<Pedido[]>('/pedidos/todos'));
  }
}
