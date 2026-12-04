import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ProfesionalService } from './profesional.service';
import { ProfesionalPerfil } from './profesional.models';
import { Cita } from '../citas/cita.models';
import { Chat } from '../citas/chat/chat';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';
import { formatearFechaLocal, formatearHoraLocal } from '../citas/fecha';

/** Acciones visibles por estado de cita (PATCH /{id}/estado permite cualquiera). */
const ACCIONES: Record<string, { label: string; destino: string; clase: string }[]> = {
  programada: [
    { label: 'Confirmar', destino: 'confirmada', clase: 'bg-emerald-600 text-white hover:bg-emerald-700' },
    { label: 'Cancelar', destino: 'cancelada', clase: 'border border-rose-200 text-rose-600 hover:bg-rose-50' },
  ],
  confirmada: [
    { label: 'Completar', destino: 'completada', clase: 'bg-emerald-600 text-white hover:bg-emerald-700' },
    { label: 'Cancelar', destino: 'cancelada', clase: 'border border-rose-200 text-rose-600 hover:bg-rose-50' },
  ],
  completada: [],
  cancelada: [],
};

const BADGE_ESTADO: Record<string, string> = {
  programada: 'bg-amber-100 text-amber-700',
  confirmada: 'bg-blue-100 text-blue-700',
  completada: 'bg-emerald-100 text-emerald-700',
  cancelada: 'bg-slate-200 text-slate-500',
};

@Component({
  selector: 'app-profesional-portal',
  imports: [RouterLink, Chat],
  templateUrl: './profesional.html',
  styleUrl: './profesional.css',
})
export class ProfesionalPortal implements OnInit {
  private service = inject(ProfesionalService);
  /** nombre de la veterinaria de la ficha (publico al template). */
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  ficha = signal<ProfesionalPerfil | null>(null);
  citas = signal<Cita[]>([]);

  cambiando = signal<number | null>(null);
  /** id de cita con el chat abierto (el Chat resuelve el contacto por su cuenta). */
  chatAbierto = signal<number | null>(null);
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
  /** agenda del dia: pendientes (programada/confirmada) cuya fecha es hoy,
   * en orden de llegada. estilo Provet Cloud. */
  agendaHoy = computed(() => {
    const hoy = new Date().toDateString();
    return this.citas()
      .filter(
        (c) =>
          (c.estado === 'programada' || c.estado === 'confirmada') &&
          new Date(c.fecha_cita).toDateString() === hoy,
      )
      .sort((a, b) => a.fecha_cita.localeCompare(b.fecha_cita));
  });

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombre de la veterinaria de la ficha
      const [ficha, citas] = await Promise.all([this.service.miFicha(), this.service.citasAsignadas()]);
      this.ficha.set(ficha);
      this.citas.set(citas);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar tu consultorio'));
    } finally {
      this.cargando.set(false);
    }
  }

  async cambiarEstado(c: Cita, estado: string): Promise<void> {
    if (this.cambiando() !== null) return;
    this.cambiando.set(c.id_cita);
    try {
      const actualizada = await this.service.cambiarEstado(c.id_cita, estado as 'programada');
      this.citas.update((lista) => lista.map((x) => (x.id_cita === actualizada.id_cita ? actualizada : x)));
      if (estado === 'cancelada' && this.chatAbierto() === c.id_cita) {
        this.chatAbierto.set(null);
      }
    } catch (err) {
      this.mostrarAviso(c.id_cita, mensajeDeError(err, 'No se pudo cambiar el estado'));
    } finally {
      this.cambiando.set(null);
    }
  }

  async abrirChat(idCita: number): Promise<void> {
    this.chatAbierto.set(this.chatAbierto() === idCita ? null : idCita);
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

  /** hora grande para la agenda: "09:30". */
  horaCita(iso: string): string {
    return formatearHoraLocal(iso);
  }

  /** nombre de la mascota; fallback para respuestas sin el campo nuevo. */
  nombreMascota(c: Cita): string {
    return c.mascota_nombre ?? `Mascota #${c.id_mascota}`;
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
