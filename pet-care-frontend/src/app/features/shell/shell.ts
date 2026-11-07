import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterOutlet } from '@angular/router';
import { AuthService } from '../../core/auth.service';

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

  /** Cierra sesion Y navega: los guards solo evaluan al navegar, si no
   * el usuario queda viendo la ruta actual con la sesion muerta. */
  salir(): void {
    this.auth.logout();
    this.router.navigate(['/login']);
  }
}
