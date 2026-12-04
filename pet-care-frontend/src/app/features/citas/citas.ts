import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgTemplateOutlet } from '@angular/common';
import { CitasService } from './citas.service';
import { Cita } from './cita.models';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';
import { AppIcon } from '../../shared/icon/icon';
import { PetIllustration } from '../../shared/pet-illustration/pet-illustration';
import { formatearFechaLocal } from './fecha';

const BADGE: Record<string, { clase: string; label: string }> = {
  programada: { clase: 'bg-tag-100 text-tag-700', label: 'Programada' },
  confirmada: { clase: 'bg-pine-100 text-pine-900', label: 'Confirmada' },
  completada: { clase: 'bg-sky-100 text-sky-800', label: 'Completada' },
  cancelada: { clase: 'bg-surface-soft text-ink-600', label: 'Cancelada' },
};

@Component({
  selector: 'app-citas',
  imports: [RouterLink, NgTemplateOutlet, AppIcon, PetIllustration],
  templateUrl: './citas.html',
  styleUrl: './citas.css',
})
export class Citas implements OnInit {
  private citasService = inject(CitasService);
  /** nombres de veterinarias/profesionales para las cards (publico al template). */
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  proximas = signal<Cita[]>([]);
  historial = signal<Cita[]>([]);

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombres para las cards, en paralelo
      const todas = await this.citasService.listar();
      // proximas: activas (programada/confirmada) ordenadas por fecha,
      // historial: completadas y canceladas, la mas reciente primero.
      this.proximas.set(
        todas
          .filter((c) => c.estado === 'programada' || c.estado === 'confirmada')
          .sort((a, b) => a.fecha_cita.localeCompare(b.fecha_cita)),
      );
      this.historial.set(
        todas
          .filter((c) => c.estado === 'completada' || c.estado === 'cancelada')
          .sort((a, b) => b.fecha_cita.localeCompare(a.fecha_cita)),
      );
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar tus citas'));
    } finally {
      this.cargando.set(false);
    }
  }

  badge(estado: string): { clase: string; label: string } {
    return BADGE[estado] ?? { clase: 'bg-surface-soft text-ink-600', label: estado };
  }

  fechaVisible(iso: string): string {
    return formatearFechaLocal(iso);
  }
}
