import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../../core/auth.service';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private auth = inject(AuthService);
  private router = inject(Router);
  private route = inject(ActivatedRoute);

  enviando = signal(false);
  error = signal<string | null>(null);

  form = new FormGroup({
    correo: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.email] }),
    contrasena: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
  });

  constructor() {
    // Ya logueado: nada que hacer en /login.
    if (this.auth.estaLogueado()) {
      this.router.navigate(['/']);
    }
  }

  async submit(): Promise<void> {
    if (this.form.invalid || this.enviando()) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    try {
      await this.auth.login(this.form.controls.correo.value, this.form.controls.contrasena.value);
      const returnUrl = this.route.snapshot.queryParamMap.get('returnUrl');
      this.router.navigate([returnUrl && returnUrl.startsWith('/') ? returnUrl : '/']);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'Correo o contraseña incorrectos'));
    } finally {
      this.enviando.set(false);
    }
  }
}

/** Extrae el mensaje 'detail' del backend si existe; si no, el genérico. */
export function mensajeDeError(err: unknown, generico: string): string {
  if (err && typeof err === 'object' && 'error' in err) {
    const e = (err as { error?: { detail?: unknown } }).error;
    if (typeof e?.detail === 'string') return e.detail;
    if (Array.isArray(e?.detail)) {
      const primero = e.detail[0] as { msg?: string };
      if (primero?.msg) return primero.msg;
    }
  }
  return generico;
}
