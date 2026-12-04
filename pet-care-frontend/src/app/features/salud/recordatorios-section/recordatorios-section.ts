import { Component, OnInit, inject, input, output, signal } from '@angular/core';
import { FormControl, FormGroup, Validators, ReactiveFormsModule } from '@angular/forms';
import { SaludService } from '../salud.service';
import { Recordatorio } from '../salud.models';
import { mensajeDeError } from '../../../core/api-error';
import { formatearFechaLocal, toISOlokal, toUtcIso } from '../../citas/fecha';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-recordatorios-section',
  imports: [ReactiveFormsModule, AppIcon],
  templateUrl: './recordatorios-section.html',
  styleUrl: './recordatorios-section.css',
})
export class RecordatoriosSection implements OnInit {
  private saludService = inject(SaludService);

  idMascota = input.required<number>();
  cambio = output<void>();

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Recordatorio[]>([]);

  guardando = signal(false);
  completandoId = signal<number | null>(null);
  editandoId = signal<number | null>(null);
  private fechaOriginalLocal = '';
  formVisible = signal(false);
  errorForm = signal<string | null>(null);

  form = new FormGroup({
    titulo: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(100)] }),
    tipo: new FormControl('', { nonNullable: true, validators: [Validators.required, Validators.maxLength(30)] }),
    fecha_programada: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    frecuencia: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(20)] }),
    descripcion: new FormControl('', { nonNullable: true, validators: [Validators.maxLength(200)] }),
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const todos = await this.saludService.recordatorios(this.idMascota());
      this.lista.set(todos.filter((r) => r.id_mascota === this.idMascota()));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los recordatorios'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirFormAlta(): void {
    this.editandoId.set(null);
    this.fechaOriginalLocal = '';
    this.form.reset({ titulo: '', tipo: '', fecha_programada: '', frecuencia: '', descripcion: '' });
    this.formVisible.set(true);
    this.errorForm.set(null);
  }

  abrirFormEdicion(r: Recordatorio): void {
    this.editandoId.set(r.id_recordatorio ?? null);
    const local = toISOlokal(new Date(r.fecha_programada));
    this.fechaOriginalLocal = local;
    this.form.reset({
      titulo: r.titulo,
      tipo: r.tipo,
      fecha_programada: local,
      frecuencia: r.frecuencia ?? '',
      descripcion: r.descripcion ?? '',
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
    const editando = this.editandoId();
    const fechaModificada = editando === null || this.form.controls.fecha_programada.value !== this.fechaOriginalLocal;
    if (fechaModificada && new Date(this.form.controls.fecha_programada.value) < new Date()) {
      this.errorForm.set('La fecha programada no puede estar en el pasado');
      return;
    }
    const v = this.form.controls;
    const base: Partial<Recordatorio> = {
      id_mascota: this.idMascota(),
      titulo: v.titulo.value,
      tipo: v.tipo.value,
      ...(fechaModificada ? { fecha_programada: toUtcIso(v.fecha_programada.value) } : {}),
      ...(v.frecuencia.value ? { frecuencia: v.frecuencia.value } : {}),
      ...(v.descripcion.value ? { descripcion: v.descripcion.value } : {}),
    };
    this.guardando.set(true);
    this.errorForm.set(null);
    try {
      if (editando !== null) {
        await this.saludService.actualizarRecordatorio(editando, base);
      } else {
        await this.saludService.crearRecordatorio(base as Recordatorio);
      }
      this.cerrarForm();
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      this.errorForm.set(mensajeDeError(err, 'No se pudo guardar el recordatorio'));
    } finally {
      this.guardando.set(false);
    }
  }

  async completar(r: Recordatorio): Promise<void> {
    if (r.id_recordatorio === undefined || this.completandoId() !== null) return;
    this.completandoId.set(r.id_recordatorio);
    try {
      await this.saludService.completarRecordatorio(r.id_recordatorio);
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo completar el recordatorio'));
    } finally {
      this.completandoId.set(null);
    }
  }

  fechaVisible(iso: string): string {
    return formatearFechaLocal(iso);
  }

  async borrar(r: Recordatorio): Promise<void> {
    if (r.id_recordatorio === undefined) return;
    if (!confirm(`¿Borrar el recordatorio "${r.titulo}"?`)) return;
    try {
      await this.saludService.borrarRecordatorio(r.id_recordatorio);
      await this.cargar();
      this.cambio.emit();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo borrar el recordatorio'));
    }
  }

  /** Para que el type datetime-local limite a futuro con min. */
  ahora: string = new Date(Date.now() - new Date().getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16);
}
