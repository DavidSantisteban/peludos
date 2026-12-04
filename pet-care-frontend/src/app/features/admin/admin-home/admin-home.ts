import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../../core/auth.service';
import { AppIcon } from '../../../shared/icon/icon';

/** Hub del panel admin: accesos a los modulos de gestion. */
@Component({
  selector: 'app-admin-home',
  imports: [RouterLink, AppIcon],
  templateUrl: './admin-home.html',
  styleUrl: './admin-home.css',
})
export class AdminHome {
  auth = inject(AuthService);
}
