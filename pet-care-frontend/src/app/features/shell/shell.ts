import { Component, DestroyRef, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { CitasService } from '../citas/citas.service';
import { TiendaService } from '../tienda/tienda.service';
import { AppIcon } from '../../shared/icon/icon';
import { PetIllustration } from '../../shared/pet-illustration/pet-illustration';

/** Layout privado: cabecera verde pino comprometida + navegacion responsiva + contenido. */
@Component({
  selector: 'app-shell',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, AppIcon, PetIllustration],
  templateUrl: './shell.html',
  styleUrl: './shell.css',
})
export class Shell {
  auth = inject(AuthService);
  private router = inject(Router);
  private citasService: CitasService;
  private destroyRef = inject(DestroyRef);

  /** badge de mensajes no leidos del chat por cita (poll cada 15 s). */
  noLeidos = signal(0);
  menuAbierto = signal(false);
  /** cantidad de items en el carrito activo (signal compartido en TiendaService). */
  private tiendaService: TiendaService;
  cantidadCarrito;
  private timer?: ReturnType<typeof setInterval>;

  constructor() {
    this.citasService = inject(CitasService);
    this.tiendaService = inject(TiendaService);
    this.cantidadCarrito = this.tiendaService.cantidadCarrito;
    void this.refrescarMensajes();
    if (this.auth.esCliente()) {
      void this.tiendaService.refrescarCantidad().catch(() => {});
    }
    this.timer = setInterval(() => {
      if (typeof document !== 'undefined' && document.hidden) return;
      void this.refrescarMensajes();
    }, 15_000);
    this.destroyRef.onDestroy(() => {
      if (this.timer) clearInterval(this.timer);
    });
  }

  private async refrescarMensajes(): Promise<void> {
    try {
      this.noLeidos.set(await this.citasService.noLeidos());
    } catch {
      // badge silencioso: reintenta con el proximo tick
    }
  }

  /** Cierra sesion Y navega: los guards solo evaluan al navegar, si no
   * el usuario queda viendo la ruta actual con la sesion muerta. */
  salir(): void {
    this.tiendaService.limpiarCantidad();
    this.auth.logout();
    void this.router.navigate(['/login']);
  }
}
