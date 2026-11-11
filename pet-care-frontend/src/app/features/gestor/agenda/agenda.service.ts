import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Cita } from '../../citas/cita.models';

/** Agenda de la clinica del gestor. Contratos: app/routers/citas_veterinarias.py
 * - GET /citas-veterinarias/clinica: todas las citas de SU veterinaria
 *   (vista de recepcion; 403 en otra).
 * - PATCH /citas-veterinarias/{id}/estado: programar/confirmar/completar/cancelar.
 * - PATCH /citas-veterinarias/{id}: reprogramar (fecha) y reasignar
 *   (profesional). No puede mover veterinaria, mascota ni estado. */
@Injectable({ providedIn: 'root' })
export class AgendaService {
  private http = inject(HttpClient);

  agenda(): Promise<Cita[]> {
    return firstValueFrom(this.http.get<Cita[]>('/citas-veterinarias/clinica'));
  }

  cambiarEstado(idCita: number, estado: string): Promise<Cita> {
    return firstValueFrom(
      this.http.patch<Cita>(`/citas-veterinarias/${idCita}/estado`, { estado }),
    );
  }

  reprogramar(idCita: number, fechaCita: string): Promise<Cita> {
    return firstValueFrom(
      this.http.patch<Cita>(`/citas-veterinarias/${idCita}`, { fecha_cita: fechaCita }),
    );
  }

  reasignar(idCita: number, idProfesional: number): Promise<Cita> {
    return firstValueFrom(
      this.http.patch<Cita>(`/citas-veterinarias/${idCita}`, { id_profesional: idProfesional }),
    );
  }
}
