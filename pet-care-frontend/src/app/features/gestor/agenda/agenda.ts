import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { NgTemplateOutlet } from '@angular/common';
import { RouterLink } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { GestorService, FichaGestor } from '../gestor.service';
import { AgendaService } from './agenda.service';
import { PersonalService, FichaProfesional } from '../personal/personal.service';
import { Cita } from '../../citas/cita.models';
import { ReferenciasService } from '../../../core/referencias.service';
import { mensajeDeError } from '../../../core/api-error';
import { formatearFechaLocal, formatearHoraLocal, toISOlokal, toUtcIso } from '../../citas/fecha';
import { AppIcon } from '../../../shared/icon/icon';
import { PetIllustration } from '../../../shared/pet-illustration/pet-illustration';

/** Acciones de estado visibles por estado (PATCH /{id}/estado). */
const ACCIONES: Record<string, { label: string; destino: string; clase: string }[]> = {
  programada: [
    { label: 'Confirmar', destino: 'confirmada', clase: 'bg-pine-700 text-white hover:bg-pine-800' },
    { label: 'Cancelar', destino: 'cancelada', clase: 'border border-rose-200 text-rose-700 hover:bg-rose-50' },
  ],
  confirmada: [
    { label: 'Completar', destino: 'completada', clase: 'bg-pine-700 text-white hover:bg-pine-800' },
    { label: 'Cancelar', destino: 'cancelada', clase: 'border border-rose-200 text-rose-700 hover:bg-rose-50' },
  ],
  completada: [],
  cancelada: [],
};

const BADGE_ESTADO: Record<string, string> = {
  programada: 'bg-tag-100 text-tag-700',
  confirmada: 'bg-sky-100 text-sky-800',
  completada: 'bg-pine-100 text-pine-900',
  cancelada: 'bg-surface-soft text-ink-600',
};

/** Agenda de la clinica: la vista de recepcion del gestor. */
@Component({
  selector: 'app-agenda-clinica',
  imports: [RouterLink, FormsModule, NgTemplateOutlet, AppIcon, PetIllustration],
  templateUrl: './agenda.html',
  styleUrl: './agenda.css',
})
export class AgendaClinica implements OnInit {
  private gestorService = inject(GestorService);
  private agendaService = inject(AgendaService);
  private personalService = inject(PersonalService);
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  ficha = signal<FichaGestor | null>(null);
  citas = signal<Cita[]>([]);
  /** profesionales activos de la clinica, para el select de reasignar. */
  equipo = signal<FichaProfesional[]>([]);

  cambiando = signal<number | null>(null);
  /** cita con el editor abierto; null = cerrado. */
  editando = signal<number | null>(null);
  /** 'fecha' = reprogramar, 'profesional' = reasignar. */
  editorModo = signal<'fecha' | 'profesional'>('fecha');
  /** minimo del datetime-local: ahora + 5 min, igual que cita-nueva. */
  ahoraLocal = toISOlokal(new Date(Date.now() + 5 * 60 * 1000));
  fechaEditor = '';
  profesionalEditor: number | null = null;
  errorEditor = signal<string | null>(null);
  avisos = signal<Record<number, string>>({});

  proximas = computed(() =>
    this.citas()
      .filter((c) => c.estado === 'programada' || c.estado === 'confirmada')
      .sort((a, b) => a.fecha_cita.localeCompare(b.fecha_cita)),
  );
  historial = computed(() =>
    this.citas()
      .filter((c) => c.estado === 'completada' || c.estado === 'cancelada')
      .sort((a, b) => b.fecha_cita.localeCompare(a.fecha_cita)),
  );
  /** agenda del dia: pendientes de hoy en orden de llegada. */
  agendaHoy = computed(() => {
    const hoy = new Date().toDateString();
    return this.proximas().filter((c) => new Date(c.fecha_cita).toDateString() === hoy);
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombres de veterinaria y equipo
      const ficha = await this.gestorService.miFicha();
      const [citas, fichas] = await Promise.all([
        this.agendaService.agenda(),
        this.personalService.listar(),
      ]);
      this.ficha.set(ficha);
      this.citas.set(citas);
      this.equipo.set(fichas.filter((f) => f.id_veterinaria === ficha.id_veterinaria && f.activo));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar la agenda de tu clínica'));
    } finally {
      this.cargando.set(false);
    }
  }

  async cambiarEstado(c: Cita, estado: string): Promise<void> {
    if (this.cambiando() !== null) return;
    this.cambiando.set(c.id_cita);
    try {
      const actualizada = await this.agendaService.cambiarEstado(c.id_cita, estado);
      this.citas.update((lista) =>
        lista.map((x) => (x.id_cita === actualizada.id_cita ? actualizada : x)),
      );
      this.cerrarEditor();
    } catch (err) {
      this.mostrarAviso(c.id_cita, mensajeDeError(err, 'No se pudo cambiar el estado'));
    } finally {
      this.cambiando.set(null);
    }
  }

  /** Abre el editor de la cita en el modo pedido; abrir el mismo cierra. */
  abrirEditor(c: Cita, modo: 'fecha' | 'profesional'): void {
    if (this.editando() === c.id_cita && this.editorModo() === modo) {
      this.cerrarEditor();
      return;
    }
    this.editando.set(c.id_cita);
    this.editorModo.set(modo);
    this.errorEditor.set(null);
    this.fechaEditor = toISOlokal(new Date(c.fecha_cita));
    this.profesionalEditor = modo === 'profesional' ? c.id_profesional : null;
  }

  cerrarEditor(): void {
    this.editando.set(null);
    this.errorEditor.set(null);
  }

  async guardarEditor(c: Cita): Promise<void> {
    this.errorEditor.set(null);
    const modo = this.editorModo();
    if (modo === 'fecha' && !this.fechaEditor) {
      this.errorEditor.set('Elegí la nueva fecha');
      return;
    }
    if (modo === 'profesional' && !this.profesionalEditor) {
      this.errorEditor.set('Elegí el profesional');
      return;
    }
    if (this.cambiando() !== null) return;
    this.cambiando.set(c.id_cita);
    try {
      const actualizada =
        modo === 'fecha'
          ? await this.agendaService.reprogramar(c.id_cita, toUtcIso(this.fechaEditor))
          : await this.agendaService.reasignar(c.id_cita, this.profesionalEditor!);
      this.citas.update((lista) =>
        lista.map((x) => (x.id_cita === actualizada.id_cita ? actualizada : x)),
      );
      this.cerrarEditor();
    } catch (err) {
      this.errorEditor.set(mensajeDeError(err, 'No se pudo actualizar la cita'));
    } finally {
      this.cambiando.set(null);
    }
  }

  acciones(estado: string) {
    return ACCIONES[estado] ?? [];
  }

  badgeEstado(estado: string): string {
    return BADGE_ESTADO[estado] ?? 'bg-slate-100 text-slate-600';
  }

  fechaCita(iso: string): string {
    return formatearFechaLocal(iso);
  }

  horaCita(iso: string): string {
    return formatearHoraLocal(iso);
  }

  nombreMascota(c: Cita): string {
    return c.mascota_nombre ?? `Mascota #${c.id_mascota}`;
  }

  nombreProfesionalDe(c: Cita): string {
    return this.refs.nombreProfesional(c.id_profesional);
  }

  private mostrarAviso(idCita: number, texto: string): void {
    this.avisos.update((a) => ({ ...a, [idCita]: texto }));
    setTimeout(() => {
      this.avisos.update((a) => {
        const copia = { ...a };
        delete copia[idCita];
        return copia;
      });
    }, 3500);
  }
}
