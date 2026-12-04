import { Component, OnInit, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { PedidosVeterinariaService } from './pedidos-veterinaria.service';
import { ESTADOS_PEDIDO, TRANSICIONES_PROFESIONAL_PEDIDO, Pedido } from '../../tienda/tienda.models';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';
import { PetIllustration } from '../../../shared/pet-illustration/pet-illustration';

@Component({
  selector: 'app-pedidos-veterinaria',
  imports: [RouterLink, AppIcon, PetIllustration],
  templateUrl: './pedidos.html',
  styleUrl: './pedidos.css',
})
export class PedidosVeterinaria implements OnInit {
  private service = inject(PedidosVeterinariaService);

  /** Ruta de retorno (binding de ruta): el portal profesional llega con
   * la default; el portal del gestor pasa '/gestor'. */
  volver = input('/profesional');

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Pedido[]>([]);
  /** pedido cuyo cambio de estado esta en vuelo */
  enCurso = signal<number | null>(null);
  /** aviso por pedido: 'Estado...' o un error corto */
  avisos = signal<Record<number, string>>({});
  /** pedido con el detalle de productos desplegado. */
  detalleAbierto = signal<number | null>(null);

  toggleDetalle(idPedido: number): void {
    this.detalleAbierto.set(this.detalleAbierto() === idPedido ? null : idPedido);
  }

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
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los pedidos de tu veterinaria'));
    } finally {
      this.cargando.set(false);
    }
  }

  /** Primer avance posible del ciclo (pendiente -> confirmado -> enviado).
   * La entrega no aparece: la cierra el cliente que recibe el paquete. */
  siguiente(estado: string): string | null {
    const opciones = (TRANSICIONES_PROFESIONAL_PEDIDO[estado] ?? []).filter((e) => e !== 'cancelado');
    return opciones[0] ?? null;
  }

  puedeCancelar(estado: string): boolean {
    return (TRANSICIONES_PROFESIONAL_PEDIDO[estado] ?? []).includes('cancelado');
  }

  async avanzar(p: Pedido): Promise<void> {
    const destino = this.siguiente(p.estado_pedido);
    if (!destino || this.enCurso() !== null) return;
    await this.cambiar(p, destino);
  }

  async cancelar(p: Pedido): Promise<void> {
    if (!confirm(`¿Cancelar el pedido #${p.id_pedido}? El stock vuelve al inventario.`)) return;
    if (this.enCurso() !== null) return;
    await this.cambiar(p, 'cancelado');
  }

  private async cambiar(p: Pedido, destino: string): Promise<void> {
    this.enCurso.set(p.id_pedido);
    try {
      const actualizado = await this.service.cambiarEstado(p.id_pedido, destino);
      this.lista.set(
        this.lista().map((q) => (q.id_pedido === actualizado.id_pedido ? actualizado : q)),
      );
      this.avisos.set({ ...this.avisos(), [p.id_pedido]: ESTADOS_PEDIDO[destino].label });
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

  botonSiguiente(estado: string): string | null {
    const destino = this.siguiente(estado);
    return destino ? ESTADOS_PEDIDO[destino]?.label ?? destino : null;
  }

  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }

  fecha(v: string): string {
    return new Date(v).toLocaleString('es', { dateStyle: 'medium', timeStyle: 'short' });
  }
}
