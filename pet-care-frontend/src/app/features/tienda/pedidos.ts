import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TiendaService } from './tienda.service';
import { Pedido } from './tienda.models';
import { mensajeDeError } from '../../core/api-error';

const ESTADOS_PEDIDO: Record<string, { clase: string; label: string }> = {
  pendiente: { clase: 'bg-amber-100 text-amber-700', label: 'Pendiente' },
  confirmado: { clase: 'bg-blue-100 text-blue-700', label: 'Confirmado' },
  procesando: { clase: 'bg-violet-100 text-violet-700', label: 'Procesando' },
  enviado: { clase: 'bg-indigo-100 text-indigo-700', label: 'Enviado' },
  entregado: { clase: 'bg-emerald-100 text-emerald-700', label: 'Entregado' },
  cancelado: { clase: 'bg-slate-200 text-slate-500', label: 'Cancelado' },
};

@Component({
  selector: 'app-pedidos',
  imports: [RouterLink],
  templateUrl: './pedidos.html',
  styleUrl: './pedidos.css',
})
export class Pedidos implements OnInit {
  private tiendaService = inject(TiendaService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Pedido[]>([]);

  ngOnInit(): void {    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const pedidos = await this.tiendaService.pedidos();
      this.lista.set(pedidos.sort((a, b) => b.fecha_pedido.localeCompare(a.fecha_pedido)));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar tus pedidos'));
    } finally {
      this.cargando.set(false);
    }
  }

  /** helper para el template: Number() no existe en el contexto de template. */
  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }

  badge(estado: string): { clase: string; label: string } {
    return ESTADOS_PEDIDO[estado] ?? { clase: 'bg-slate-100 text-slate-600', label: estado };
  }
}
