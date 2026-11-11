import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormControl, FormGroup, Validators, ReactiveFormsModule, FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { CitasService } from './citas.service';
import { ProfesionalPublico, Veterinaria } from './cita.models';
import { Cita } from './cita.models';
import { Mascota } from '../mascotas/mascota.models';
import { mensajeDeError } from '../../core/api-error';
import { toISOlokal } from './fecha';

@Component({
  selector: 'app-cita-nueva',
  imports: [ReactiveFormsModule, RouterLink, FormsModule],
  templateUrl: './cita-nueva.html',
  styleUrl: './cita-nueva.css',
})
export class CitaNueva implements OnInit {
  private citasService = inject(CitasService);
  private router = inject(Router);

  cargando = signal(true);
  enviando = signal(false);
  errorCarga = signal<string | null>(null);
  errorForm = signal<string | null>(null);

  mascotas = signal<Mascota[]>([]);
  veterinarias = signal<Veterinaria[]>([]);
  profesionales = signal<ProfesionalPublico[]>([]);

  /** veterinaria elegida en el select (los form controls no disparan
   *  recalculo de computed: se copia a un signal). */
  vetSeleccionada = signal('');

  /** profesionales de la veterinaria elegida (backend exige correspondencia). */
  proDeVet = computed(() =>
    this.profesionales().filter(
      (p) => p.id_veterinaria === Number(this.vetSeleccionada()),
    ),
  );

  /** min local para el datetime. */
  ahoraLocal = toISOlokal(new Date(Date.now() + 5 * 60 * 1000));

  form = new FormGroup({
    id_mascota: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    id_veterinaria: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    id_profesional: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    fecha_cita: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    motivo: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(120)] }),
    notas: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(200)] }),
  });

  ngOnInit(): void {
    void this.cargar();
  }

  /** Al cambiar de veterinaria, invalida el profesional elegido. */
  vetCambiada(vetId: string): void {
    this.vetSeleccionada.set(vetId);
    this.form.controls.id_profesional.setValue('');
  }

  /** profesional elegido pertenece a la veterinaria elegida. */
  profesionalValido(): boolean {
    const pro = this.form.controls.id_profesional.value;
    const vet = this.form.controls.id_veterinaria.value;
    if (!pro || !vet) return false;
    return this.proDeVet().some((p) => p.id_profesional === Number(pro));
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.errorCarga.set(null);
    try {
      const [m, v, p] = await Promise.all([
        this.citasService.mascotas(),
        this.citasService.veterinarias(),
        this.citasService.profesionales(),
      ]);
      this.mascotas.set(m);
      this.veterinarias.set(v);
      this.profesionales.set(p);
      if (m.length === 0) {
        this.errorCarga.set('Primero registra una mascota para pedir una cita.');
      }
    } catch (err) {
      this.errorCarga.set(mensajeDeError(err, 'No se pudieron cargar los datos del formulario'));
    } finally {
      this.cargando.set(false);
    }
  }

  async submit(): Promise<void> {
    if (this.form.invalid || this.enviando()) {
      this.form.markAllAsTouched();
      // antes de esto el click con form incompleto no mostraba nada
      // (parecia que el boton no funcionaba): mensaje visible por campo
      // y global.
      this.errorForm.set('Revisa los campos marcados: faltan datos obligatorios.');
      return;
    }
    const v = this.form.controls;
    if (!this.idMascotaPropia()) {
      this.errorForm.set('La mascota elegida no existe o no es tuya');
      return;
    }
    if (!this.profesionalValido()) {
      this.errorForm.set('El profesional elegido no pertenece a la veterinaria indicada');
      return;
    }
    this.enviando.set(true);
    this.errorForm.set(null);
    try {
      await this.citasService.crear({
        id_mascota: Number(v.id_mascota.value),
        id_veterinaria: Number(v.id_veterinaria.value),
        id_profesional: Number(v.id_profesional.value),
        fecha_cita: toISOlokal(new Date(v.fecha_cita.value)),
        motivo: v.motivo.value,
        ...(v.notas.value ? { notas: v.notas.value } : {}),
      } as Omit<Cita, 'id_cita' | 'estado' | 'fecha_creacion'>);
      void this.router.navigate(['/citas']);
    } catch (err) {
      this.errorForm.set(mensajeDeError(err, 'No se pudo crear la cita'));
    } finally {
      this.enviando.set(false);
    }
  }

  private idMascotaPropia(): boolean {
    const id = Number(this.form.controls.id_mascota.value);
    return this.mascotas().some((m) => m.id_mascota === id);
  }
}
