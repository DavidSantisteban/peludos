import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TiendaService } from './tienda.service';
import { Pedido } from './tienda.models';
import { ResenasService } from '../resenas/resenas.service';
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
  imports: [RouterLink, FormsModule],
  templateUrl: './pedidos.html',
  styleUrl: './pedidos.css',
})
export class Pedidos implements OnInit {
  private tiendaService = inject(TiendaService);
  private resenasService = inject(ResenasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Pedido[]>([]);

  /** pedido que tiene el form de resena abierto. */
  resenaAbierta = signal<number | null>(null);
  /** calificacion elegida por pedido (default 5). */
  calificaciones = signal<Record<number, number>>({});
  comentarios = signal<Record<number, string>>({});
  enviandoResena = signal(false);
  /** avisos temporales por pedido: '✔ Resena enviada' o error. */
  avisosResena = signal<Record<number, string>>({});

  ngOnInit(): void {
    void this.cargar();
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

  toggleResena(idPedido: number): void {
    this.resenaAbierta.set(this.resenaAbierta() === idPedido ? null : idPedido);
    if (this.resenaAbierta() === idPedido && !(idPedido in this.calificaciones())) {
      this.calificaciones.update((c) => ({ ...c, [idPedido]: 5 }));
    }
  }

  setCalificacion(idPedido: number, valor: number): void {
    this.calificaciones.update((c) => ({ ...c, [idPedido]: valor }));
  }

  setComentario(idPedido: number, texto: string): void {
    this.comentarios.update((c) => ({ ...c, [idPedido]: texto }));
  }

  calificacionDe(idPedido: number): number {
    return this.calificaciones()[idPedido] ?? 5;
  }

  comentarioDe(idPedido: number): string {
    return this.comentarios()[idPedido] ?? '';
  }

  async enviarResena(p: Pedido): Promise<void> {
    this.enviandoResena.set(true);
    try {
      await this.resenasService.crear(p.id_veterinaria, this.calificacionDe(p.id_pedido), this.comentarioDe(p.id_pedido), p.id_pedido);
      this.resenaAbierta.set(null);
      this.mostrarAviso(p.id_pedido, '✔ Reseña enviada, gracias');
    } catch (err) {
      this.mostrarAviso(p.id_pedido, mensajeDeError(err, 'No se pudo enviar la reseña'));
    } finally {
      this.enviandoResena.set(false);
    }
  }

  private mostrarAviso(idPedido: number, texto: string): void {
    this.avisosResena.update((a) => ({ ...a, [idPedido]: texto }));
    setTimeout(() => {
      this.avisosResena.update((a) => {
        const copia = { ...a };
        delete copia[idPedido];
        return copia;
      });
    }, 3500);
  }

  /** helper para el template: Number() no existe en el contexto de template. */
  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }

  badge(estado: string): { clase: string; label: string } {
    return ESTADOS_PEDIDO[estado] ?? { clase: 'bg-slate-100 text-slate-600', label: estado };
  }
}
