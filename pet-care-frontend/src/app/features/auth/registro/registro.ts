import { Component, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from '../../../core/auth.service';
import { mensajeDeError } from '../../../core/api-error';
import { PetIllustration } from '../../../shared/pet-illustration/pet-illustration';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-registro',
  imports: [ReactiveFormsModule, RouterLink, PetIllustration, AppIcon],
  templateUrl: './registro.html',
})
export class Registro {
  private auth = inject(AuthService);
  private router = inject(Router);

  enviando = signal(false);
  error = signal<string | null>(null);

  form = new FormGroup({
    nombre: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    correo: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.email] }),
    telefono: new FormControl('', { nonNullable: true }),
    direccion: new FormControl('', { nonNullable: true }),
    contrasena: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.minLength(8)],
    }),
  });

  async submit(): Promise<void> {
    if (this.form.invalid || this.enviando()) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);
    try {
      await this.auth.registrar({
        nombre_completo: this.form.controls.nombre.value,
        correo_electronico: this.form.controls.correo.value,
        telefono: this.form.controls.telefono.value || undefined,
        direccion: this.form.controls.direccion.value || undefined,
        contrasena: this.form.controls.contrasena.value,
      });
      this.router.navigate(['/']);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo crear la cuenta'));
    } finally {
      this.enviando.set(false);
    }
  }
}
