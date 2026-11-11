import { Component, DestroyRef, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { CitasService } from '../citas/citas.service';
import { TiendaService } from '../tienda/tienda.service';

/** Layout privado: nav superior + contenido. Lo comparten cliente y admin. */
@Component({
  selector: 'app-shell',
  imports: [RouterLink, RouterOutlet],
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
  /** cantidad de items en el carrito activo (mismo ciclo de poll). */
  cantidadCarrito = signal(0);
  private tiendaService: TiendaService;
  private timer?: ReturnType<typeof setInterval>;

  constructor() {
    this.citasService = inject(CitasService);
    this.tiendaService = inject(TiendaService);
    void this.refrescarBadges();
    this.timer = setInterval(() => void this.refrescarBadges(), 15_000);
    this.destroyRef.onDestroy(() => {
      if (this.timer) clearInterval(this.timer);
    });
  }

  private async refrescarBadges(): Promise<void> {
    try {
      this.noLeidos.set(await this.citasService.noLeidos());
    } catch {
      // badge silencioso: reintenta con el proximo tick
    }
    try {
      const carrito = await this.tiendaService.carritoActivo();
      const detalles = await this.tiendaService.detallesDe(carrito.id_carrito);
      this.cantidadCarrito.set(detalles.reduce((acc, d) => acc + d.cantidad, 0));
    } catch {
      // badge silencioso del carrito
    }
  }

  /** Cierra sesion Y navega: los guards solo evaluan al navegar, si no
   * el usuario queda viendo la ruta actual con la sesion muerta. */
  salir(): void {
    this.auth.logout();
    void this.router.navigate(['/login']);
  }
}
