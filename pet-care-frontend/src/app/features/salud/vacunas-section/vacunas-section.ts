import { Component, OnInit, inject, input, output, signal } from '@angular/core';
import { FormControl, FormGroup, Validators, FormsModule, ReactiveFormsModule } from '@angular/forms';
import { SaludService } from '../salud.service';
import { Vacuna } from '../salud.models';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-vacunas-section',
  imports: [FormsModule, ReactiveFormsModule, AppIcon],
  templateUrl: './vacunas-section.html',
  styleUrl: './vacunas-section.css',
})
export class VacunasSection implements OnInit {
  private saludService = inject(SaludService);

  /** Mascota sobre la que se muestran/crean vacunas. */
  idMascota = input.required<number>();
  cambio = output<void>();

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Vacuna[]>([]);
  todas = signal<Vacuna[]>([]); // cache del listado completo del usuario

  guardando = signal(false);
  editandoId = signal<number | null>(null); // null = alta
  formVisible = signal(false);
  errorForm = signal<string | null>(null);

  form = new FormGroup({
    nombre_vacuna: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(60)] }),
    fecha_aplicacion: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    fecha_proxima_dosis: new FormControl('', { nonNullable: true }),
    numero_dosis: new FormControl(1, { nonNullable: true, validators: [Validators.required, Validators.min(1)] }),
    lote: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(60)] }),
    veterinario_nombre: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(60)] }),
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const todas = await this.saludService.vacunas(this.idMascota());
      this.todas.set(todas);
      this.lista.set(todas.filter((v) => v.id_mascota === this.idMascota()));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar las vacunas'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirFormAlta(): void {
    this.editandoId.set(null);
    this.form.reset({ nombre_vacuna: '', fecha_aplicacion: '', fecha_proxima_dosis: '', numero_dosis: 1, lote: '', veterinario_nombre: '' });
    this.formVisible.set(true);
    this.errorForm.set(null);
  }

  abrirFormEdicion(v: Vacuna): void {
    this.editandoId.set(v.id_vacuna ?? null);
    this.form.reset({
      nombre_vacuna: v.nombre_vacuna,
      fecha_aplicacion: v.fecha_aplicacion.slice(0, 10),
      fecha_proxima_dosis: v.fecha_proxima_dosis?.slice(0, 10) ?? '',
      numero_dosis: v.numero_dosis,
      lote: v.lote ?? '',
      veterinario_nombre: v.veterinario_nombre ?? '',
    });
    this.formVisible.set(true);
    this.errorForm.set(null);
  }

  cerrarForm(): void {
    this.formVisible.set(false);
    this.errorForm.set(null);
  }

  async submit(): Promise<void> {
    if (this.form.invalid || this.guardando()) {
      this.form.markAllAsTouched();
      return;
    }
    const v = this.form.controls;
    const base = {
      id_mascota: this.idMascota(),
      nombre_vacuna: v.nombre_vacuna.value,
      fecha_aplicacion: v.fecha_aplicacion.value,
      numero_dosis: v.numero_dosis.value,
      ...(v.fecha_proxima_dosis.value ? { fecha_proxima_dosis: v.fecha_proxima_dosis.value } : {}),
      ...(v.lote.value ? { lote: v.lote.value } : {}),
      ...(v.veterinario_nombre.value ? { veterinario_nombre: v.veterinario_nombre.value } : {}),
    };
    this.guardando.set(true);
    this.errorForm.set(null);
    try {
      const editando = this.editandoId();
      if (editando !== null) {
        await this.saludService.actualizarVacuna(editando, base);
      } else {
        await this.saludService.crearVacuna(base as Vacuna);
      }
      this.cerrarForm();
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      this.errorForm.set(mensajeDeError(err, 'No se pudo guardar la vacuna'));
    } finally {
      this.guardando.set(false);
    }
  }

  async borrar(v: Vacuna): Promise<void> {
    if (v.id_vacuna === undefined) return;
    if (!confirm(`¿Borrar la vacuna "${v.nombre_vacuna}" (dosis ${v.numero_dosis})?`)) return;
    try {
      await this.saludService.borrarVacuna(v.id_vacuna);
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo borrar la vacuna'));
    }
  }

  /** clase visual ordenada por fecha próxima. */
  ordenadas(): Vacuna[] {
    return [...this.lista()].sort((a, b) =>
      (a.fecha_proxima_dosis ?? a.fecha_aplicacion).localeCompare(b.fecha_proxima_dosis ?? b.fecha_aplicacion),
    );
  }
}
