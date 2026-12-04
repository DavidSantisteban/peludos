import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../../core/auth.service';
import { mensajeDeError } from '../../../core/api-error';
import { PetIllustration } from '../../../shared/pet-illustration/pet-illustration';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-login',
  imports: [ReactiveFormsModule, RouterLink, PetIllustration, AppIcon],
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
