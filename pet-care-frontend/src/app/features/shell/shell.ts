import { Component, DestroyRef, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { CitasService } from '../citas/citas.service';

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
  private citasService = inject(CitasService);
  private destroyRef = inject(DestroyRef);

  /** badge de mensajes no leidos del chat por cita (poll cada 15 s). */
  noLeidos = signal(0);
  private timer?: ReturnType<typeof setInterval>;

  constructor() {
    void this.refrescarBadge();
    this.timer = setInterval(() => void this.refrescarBadge(), 15_000);
    this.destroyRef.onDestroy(() => {
      if (this.timer) clearInterval(this.timer);
    });
  }

  private async refrescarBadge(): Promise<void> {
    try {
      this.noLeidos.set(await this.citasService.noLeidos());
    } catch {
      // badge silencioso: reintenta con el proximo tick
    }
  }

  /** Cierra sesion Y navega: los guards solo evaluan al navegar, si no
   * el usuario queda viendo la ruta actual con la sesion muerta. */
  salir(): void {
    this.auth.logout();
    void this.router.navigate(['/login']);
  }
}
