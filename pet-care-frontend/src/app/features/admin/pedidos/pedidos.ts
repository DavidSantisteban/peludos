import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AdminPedidosService } from './pedidos.service';
import { ESTADOS_PEDIDO, TRANSICIONES_PEDIDO, Pedido } from '../../tienda/tienda.models';
import { mensajeDeError } from '../../../core/api-error';

@Component({
  selector: 'app-admin-pedidos',
  imports: [RouterLink, FormsModule],
  templateUrl: './pedidos.html',
  styleUrl: './pedidos.css',
})
export class AdminPedidos implements OnInit {
  private service = inject(AdminPedidosService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Pedido[]>([]);
  /** pedido cuyo cambio de estado esta en vuelo */
  enCurso = signal<number | null>(null);
  avisos = signal<Record<number, string>>({});

  /** 0 = todos los estados */
  filtroEstado = signal('');
  visibles = computed(() => {
    const filtro = this.filtroEstado();
    return filtro ? this.lista().filter((p) => p.estado_pedido === filtro) : this.lista();
  });
  /** contadores por estado, en el orden del ciclo de vida. */
  porEstado = computed(() => {
    const contando: Record<string, number> = {};
    for (const p of this.lista()) contando[p.estado_pedido] = (contando[p.estado_pedido] ?? 0) + 1;
    return Object.keys(ESTADOS_PEDIDO)
      .filter((estado) => contando[estado])
      .map((estado) => ({ estado, total: contando[estado] }));
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    this.avisos.set({});
    try {
      this.lista.set(
        (await this.service.listar()).sort((a, b) =>
          b.fecha_pedido.localeCompare(a.fecha_pedido),
        ),
      );
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los pedidos'));
    } finally {
      this.cargando.set(false);
    }
  }

  opciones(estado: string): string[] {
    return TRANSICIONES_PEDIDO[estado] ?? [];
  }

  async cambiar(p: Pedido, destino: string): Promise<void> {
    if (this.enCurso() !== null) return;
    this.enCurso.set(p.id_pedido);
    try {
      const actualizado = await this.service.cambiarEstado(p.id_pedido, destino);
      this.lista.set(
        this.lista().map((q) => (q.id_pedido === actualizado.id_pedido ? actualizado : q)),
      );
      this.avisos.set({ ...this.avisos(), [p.id_pedido]: '✔ ' + ESTADOS_PEDIDO[destino].label });
    } catch (err) {
      this.avisos.set({
        ...this.avisos(),
        [p.id_pedido]: mensajeDeError(err, 'No se pudo cambiar el estado'),
      });
    } finally {
      this.enCurso.set(null);
    }
  }

  badge(estado: string): string {
    return ESTADOS_PEDIDO[estado]?.clase ?? 'bg-slate-100 text-slate-600';
  }

  etiqueta(estado: string): string {
    return ESTADOS_PEDIDO[estado]?.label ?? estado;
  }

  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }

  fecha(v: string): string {
    return new Date(v).toLocaleString('es', { dateStyle: 'medium', timeStyle: 'short' });
  }
}
