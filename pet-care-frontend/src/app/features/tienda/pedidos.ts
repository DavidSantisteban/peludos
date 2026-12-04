import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TiendaService } from './tienda.service';
import { ESTADOS_PEDIDO, TRANSICIONES_CLIENTE_PEDIDO, Pedido } from './tienda.models';
import { ResenasService } from '../resenas/resenas.service';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';
import { AppIcon } from '../../shared/icon/icon';
import { PetIllustration } from '../../shared/pet-illustration/pet-illustration';

@Component({
  selector: 'app-pedidos',
  imports: [RouterLink, FormsModule, AppIcon, PetIllustration],
  templateUrl: './pedidos.html',
  styleUrl: './pedidos.css',
})
export class Pedidos implements OnInit {
  private tiendaService = inject(TiendaService);
  private resenasService = inject(ResenasService);
  /** nombre de la veterinaria de cada pedido (publico al template). */
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Pedido[]>([]);

  /** pedido con un cambio de estado en vuelo (cancelar/confirmar). */
  cambiando = signal<number | null>(null);
  /** aviso por pedido: resena, cancelacion o error corto. */
  avisos = signal<Record<number, string>>({});

  /** pedido que tiene el form de resena abierto. */
  resenaAbierta = signal<number | null>(null);
  /** pedido con el detalle de productos desplegado. */
  detalleAbierto = signal<number | null>(null);
  /** calificacion elegida por pedido (default 5). */
  calificaciones = signal<Record<number, number>>({});
  comentarios = signal<Record<number, string>>({});
  enviandoResena = signal(false);

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombres de veterinarias, en paralelo
      const pedidos = await this.tiendaService.pedidos();
      this.lista.set(pedidos.sort((a, b) => b.fecha_pedido.localeCompare(a.fecha_pedido)));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar tus pedidos'));
    } finally {
      this.cargando.set(false);
    }
  }

  /** Reglas del backend (app/routers/pedidos.py): el cliente cancela
   * mientras la veterinaria no prepara el pedido. */
  puedeCancelar(p: Pedido): boolean {
    return (TRANSICIONES_CLIENTE_PEDIDO[p.estado_pedido] ?? []).includes('cancelado');
  }

  /** La entrega la cierra quien recibio el paquete: solo desde 'enviado'. */
  puedeConfirmar(p: Pedido): boolean {
    return (TRANSICIONES_CLIENTE_PEDIDO[p.estado_pedido] ?? []).includes('entregado');
  }

  async cancelar(p: Pedido): Promise<void> {
    if (!confirm(`¿Cancelar el pedido #${p.id_pedido}? El stock vuelve al inventario.`)) return;
    if (this.cambiando() !== null) return;
    this.cambiando.set(p.id_pedido);
    try {
      const actualizado = await this.tiendaService.cambiarEstadoPedido(p.id_pedido, 'cancelado');
      this.lista.set(
        this.lista().map((q) => (q.id_pedido === actualizado.id_pedido ? actualizado : q)),
      );
      this.mostrarAviso(p.id_pedido, 'Pedido cancelado');
    } catch (err) {
      this.mostrarAviso(p.id_pedido, mensajeDeError(err, 'No se pudo cancelar el pedido'));
    } finally {
      this.cambiando.set(null);
    }
  }

  async confirmarRecepcion(p: Pedido): Promise<void> {
    if (this.cambiando() !== null) return;
    this.cambiando.set(p.id_pedido);
    try {
      const actualizado = await this.tiendaService.cambiarEstadoPedido(p.id_pedido, 'entregado');
      this.lista.set(
        this.lista().map((q) => (q.id_pedido === actualizado.id_pedido ? actualizado : q)),
      );
      this.mostrarAviso(p.id_pedido, 'Recepción confirmada, ¡gracias!');
    } catch (err) {
      this.mostrarAviso(p.id_pedido, mensajeDeError(err, 'No se pudo confirmar la recepción'));
    } finally {
      this.cambiando.set(null);
    }
  }

  toggleResena(idPedido: number): void {
    this.resenaAbierta.set(this.resenaAbierta() === idPedido ? null : idPedido);
    if (this.resenaAbierta() === idPedido && !(idPedido in this.calificaciones())) {
      this.calificaciones.update((c) => ({ ...c, [idPedido]: 5 }));
    }
  }

  toggleDetalle(idPedido: number): void {
    this.detalleAbierto.set(this.detalleAbierto() === idPedido ? null : idPedido);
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
      this.mostrarAviso(p.id_pedido, 'Reseña enviada, gracias');
    } catch (err) {
      this.mostrarAviso(p.id_pedido, mensajeDeError(err, 'No se pudo enviar la reseña'));
    } finally {
      this.enviandoResena.set(false);
    }
  }

  private mostrarAviso(idPedido: number, texto: string): void {
    this.avisos.update((a) => ({ ...a, [idPedido]: texto }));
    setTimeout(() => {
      this.avisos.update((a) => {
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
