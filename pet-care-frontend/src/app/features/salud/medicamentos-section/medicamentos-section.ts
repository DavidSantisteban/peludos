import { Component, OnInit, inject, input, output, signal } from '@angular/core';
import { FormControl, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { SaludService } from '../salud.service';
import { Medicamento } from '../salud.models';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-medicamentos-section',
  imports: [ReactiveFormsModule, AppIcon],
  templateUrl: './medicamentos-section.html',
  styleUrl: './medicamentos-section.css',
})
export class MedicamentosSection implements OnInit {
  private saludService = inject(SaludService);

  idMascota = input.required<number>();
  cambio = output<void>();

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Medicamento[]>([]);

  guardando = signal(false);
  editandoId = signal<number | null>(null);
  formVisible = signal(false);
  errorForm = signal<string | null>(null);

  form = new FormGroup({
    nombre_medicamento: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(60)] }),
    dosis: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(50)] }),
    unidad_medida: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(30)] }),
    frecuencia_administracion: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(50)] }),
    fecha_inicio: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    fecha_fin: new FormControl('', { nonNullable: true }),
    observaciones: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(200)] }),
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const todas = await this.saludService.medicamentos(this.idMascota());
      this.lista.set(todas.filter((m) => m.id_mascota === this.idMascota()));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los medicamentos'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirFormAlta(): void {
    this.editandoId.set(null);
    this.form.reset({ nombre_medicamento: '', dosis: '', unidad_medida: '', frecuencia_administracion: '', fecha_inicio: '', fecha_fin: '', observaciones: '' });
    this.formVisible.set(true);
    this.errorForm.set(null);
  }

  abrirFormEdicion(m: Medicamento): void {
    this.editandoId.set(m.id_medicamento ?? null);
    this.form.reset({
      nombre_medicamento: m.nombre_medicamento,
      dosis: m.dosis ?? '',
      unidad_medida: m.unidad_medida ?? '',
      frecuencia_administracion: m.frecuencia_administracion ?? '',
      fecha_inicio: m.fecha_inicio.slice(0, 10),
      fecha_fin: m.fecha_fin?.slice(0, 10) ?? '',
      observaciones: m.observaciones ?? '',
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
    if (this.form.controls.fecha_fin.value && this.form.controls.fecha_fin.value < this.form.controls.fecha_inicio.value) {
      this.errorForm.set('La fecha de fin no puede ser anterior a la de inicio');
      return;
    }
    const v = this.form.controls;
    const base = {
      id_mascota: this.idMascota(),
      nombre_medicamento: v.nombre_medicamento.value,
      fecha_inicio: v.fecha_inicio.value,
      ...(v.dosis.value ? { dosis: v.dosis.value } : {}),
      ...(v.unidad_medida.value ? { unidad_medida: v.unidad_medida.value } : {}),
      ...(v.frecuencia_administracion.value ? { frecuencia_administracion: v.frecuencia_administracion.value } : {}),
      ...(v.fecha_fin.value ? { fecha_fin: v.fecha_fin.value } : {}),
      ...(v.observaciones.value ? { observaciones: v.observaciones.value } : {}),
    };
    this.guardando.set(true);
    this.errorForm.set(null);
    try {
      const editando = this.editandoId();
      if (editando !== null) {
        await this.saludService.actualizarMedicamento(editando, base);
      } else {
        await this.saludService.crearMedicamento(base as Medicamento);
      }
      this.cerrarForm();
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      this.errorForm.set(mensajeDeError(err, 'No se pudo guardar el medicamento'));
    } finally {
      this.guardando.set(false);
    }
  }

  async borrar(m: Medicamento): Promise<void> {
    if (m.id_medicamento === undefined) return;
    if (!confirm(`¿Borrar el medicamento "${m.nombre_medicamento}"?`)) return;
    try {
      await this.saludService.borrarMedicamento(m.id_medicamento);
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo borrar el medicamento'));
    }
  }
}
