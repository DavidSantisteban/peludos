import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { ProfesionalPerfil } from './profesional.models';
import { Cita } from '../citas/cita.models';

/** Estados de cita exactos del backend (schemas/cita_veterinaria.py ESTADOS_CITA). */
export const ESTADOS_CITA = ['programada', 'confirmada', 'completada', 'cancelada'] as const;
export type TipoEstadoCita = (typeof ESTADOS_CITA)[number];

/**
 * API del portal profesional. Contratos: app/routers/profesionales.py
 * (/me) y citas_veterinarias.py (/mias, PATCH /{id}/estado).
 */
@Injectable({ providedIn: 'root' })
export class ProfesionalService {
  private http = inject(HttpClient);

  /** GET /profesionales/me: la ficha vinculada a la cuenta profesional. */
  miFicha(): Promise<ProfesionalPerfil> {
    return firstValueFrom(this.http.get<ProfesionalPerfil>('/profesionales/me'));
  }

  /** GET /citas-veterinarias/mias: citas asignadas a la cuenta autenticada. */
  citasAsignadas(): Promise<Cita[]> {
    return firstValueFrom(this.http.get<Cita[]>('/citas-veterinarias/mias'));
  }

  /** PATCH /citas-veterinarias/{id}/estado: solo el profesional asignado. */
  cambiarEstado(idCita: number, estado: TipoEstadoCita): Promise<Cita> {
    return firstValueFrom(
      this.http.patch<Cita>(`/citas-veterinarias/${idCita}/estado`, { estado }),
    );
  }
}
