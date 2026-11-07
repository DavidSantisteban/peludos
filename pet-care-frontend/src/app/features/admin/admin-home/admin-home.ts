import { Component, inject } from '@angular/core';
import { AuthService } from '../../../core/auth.service';

/** Placeholder del panel admin. Los módulos reales llegan en la fase F3. */
@Component({
  selector: 'app-admin-home',
  imports: [],
  templateUrl: './admin-home.html',
  styleUrl: './admin-home.css',
})
export class AdminHome {
  auth = inject(AuthService);
}
