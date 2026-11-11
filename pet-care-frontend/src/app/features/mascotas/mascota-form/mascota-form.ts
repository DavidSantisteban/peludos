import { Component, OnInit, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators, AbstractControl, ValidatorFn } from '@angular/forms';
import { Router, RouterLink, ActivatedRoute } from '@angular/router';
import { MascotasService } from '../mascota.service';
import { mensajeDeError } from '../../../core/api-error';

/** Alta y edición comparten formulario: /mascotas/nueva y /mascotas/:id. */
@Component({
  selector: 'app-mascota-form',
  imports: [ReactiveFormsModule, RouterLink],
  templateUrl: './mascota-form.html',
  styleUrl: './mascota-form.css',
})
export class MascotaForm implements OnInit {
  private mascotasService = inject(MascotasService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);

  idMascota = signal<number | null>(null);
  cargando = signal(false);
  enviando = signal(false);
  error = signal<string | null>(null);
  hoy = new Date().toISOString().slice(0, 10); // máximo para fecha_nacimiento

  form = new FormGroup({
    nombre: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(50)] }),
    especie: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(30)] }),
    raza: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(50)] }),
    sexo: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    fecha_nacimiento: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, noFutura()],
    }),
    peso_kg: new FormControl<number | null>(null, {
      nonNullable: true,
      validators: [Validators.required, Validators.min(0.01)],
    }),
    color_mascota: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(30)] }),
    numero_chip: new FormControl('', {
      nonNullable: true,
      validators: [Validators.pattern(/^.{15}$/)],
    }),
    foto_url: new FormControl('', { nonNullable: true }),
    alergias: new FormControl('', { nonNullable: true }),
    condiciones_medicas: new FormControl('', { nonNullable: true }),
  });

  async ngOnInit(): Promise<void> {
    const id = this.route.snapshot.paramMap.get('id');
    if (!id) return;

    this.idMascota.set(Number(id));
    this.cargando.set(true);
    try {
      const m = await this.mascotasService.obtener(Number(id));
      this.form.patchValue({
        nombre: m.nombre,
        especie: m.especie,
        raza: m.raza,
        sexo: m.sexo,
        fecha_nacimiento: m.fecha_nacimiento.slice(0, 10),
        peso_kg: Number(m.peso_kg),
        color_mascota: m.color_mascota,
        numero_chip: m.numero_chip ?? '',
        foto_url: m.foto_url ?? '',
        alergias: m.alergias ?? '',
        condiciones_medicas: m.condiciones_medicas ?? '',
      });
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar la mascota'));
    } finally {
      this.cargando.set(false);
    }
  }

  async submit(): Promise<void> {
    if (this.form.invalid || this.enviando()) {
      this.form.markAllAsTouched();
      return;
    }
    this.enviando.set(true);
    this.error.set(null);

    const v = this.form.controls;
    // Los opcionales solo viajan si tienen valor (el backend rechaza strings vacíos).
    const datos = {
      nombre: v.nombre.value,
      especie: v.especie.value,
      raza: v.raza.value,
      sexo: v.sexo.value,
      fecha_nacimiento: v.fecha_nacimiento.value,
      peso_kg: v.peso_kg.value!, // garantizado por Validators.required al llegar aquí
      color_mascota: v.color_mascota.value,
      ...(v.numero_chip.value ? { numero_chip: v.numero_chip.value } : {}),
      ...(v.foto_url.value ? { foto_url: v.foto_url.value } : {}),
      ...(v.alergias.value ? { alergias: v.alergias.value } : {}),
      ...(v.condiciones_medicas.value ? { condiciones_medicas: v.condiciones_medicas.value } : {}),
    };

    try {
      const id = this.idMascota();
      if (id !== null) {
        await this.mascotasService.actualizar(id, datos);
      } else {
        await this.mascotasService.crear(datos);
      }
      void this.router.navigate(['/mascotas']);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo guardar la mascota'));
    } finally {
      this.enviando.set(false);
    }
  }
}

/** El backend exige fecha_nacimiento <= hoy. Validator alineado. */
export function noFutura(): ValidatorFn {
  return (control) => {
    if (!control.value) return null;
    return control.value > new Date().toISOString().slice(0, 10) ? { futura: true } : null;
  };
}
