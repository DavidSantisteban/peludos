import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Vacuna, Medicamento, Recordatorio } from './salud.models';

/** API de salud (contratos: app/routers/vacunas.py, medicamentos.py, recordatorios.py). */
@Injectable({ providedIn: 'root' })
export class SaludService {
  private http = inject(HttpClient);

  // ---- Vacunas (delete responde 204 sin cuerpo) ----
  vacunas(idMascota?: number): Promise<Vacuna[]> {
    const url = idMascota !== undefined ? `/vacunas?id_mascota=${idMascota}` : '/vacunas';
    return firstValueFrom(this.http.get<Vacuna[]>(url));
  }
  crearVacuna(datos: Vacuna): Promise<Vacuna> {
    return firstValueFrom(this.http.post<Vacuna>('/vacunas', datos));
  }
  actualizarVacuna(id: number, datos: Partial<Vacuna>): Promise<Vacuna> {
    return firstValueFrom(this.http.patch<Vacuna>(`/vacunas/${id}`, datos));
  }
  borrarVacuna(id: number): Promise<void> {
    return firstValueFrom(this.http.delete<void>(`/vacunas/${id}`));
  }

  // ---- Medicamentos ----
  medicamentos(idMascota?: number): Promise<Medicamento[]> {
    const url = idMascota !== undefined ? `/medicamentos?id_mascota=${idMascota}` : '/medicamentos';
    return firstValueFrom(this.http.get<Medicamento[]>(url));
  }
  crearMedicamento(datos: Medicamento): Promise<Medicamento> {
    return firstValueFrom(this.http.post<Medicamento>('/medicamentos', datos));
  }
  actualizarMedicamento(id: number, datos: Partial<Medicamento>): Promise<Medicamento> {
    return firstValueFrom(this.http.patch<Medicamento>(`/medicamentos/${id}`, datos));
  }
  borrarMedicamento(id: number): Promise<Medicamento> {
    return firstValueFrom(this.http.delete<Medicamento>(`/medicamentos/${id}`));
  }

  // ---- Recordatorios ----
  recordatorios(idMascota?: number): Promise<Recordatorio[]> {
    const url = idMascota !== undefined ? `/recordatorios?id_mascota=${idMascota}` : '/recordatorios';
    return firstValueFrom(this.http.get<Recordatorio[]>(url));
  }
  crearRecordatorio(datos: Recordatorio): Promise<Recordatorio> {
    return firstValueFrom(this.http.post<Recordatorio>('/recordatorios', datos));
  }
  actualizarRecordatorio(id: number, datos: Partial<Recordatorio>): Promise<Recordatorio> {
    return firstValueFrom(this.http.patch<Recordatorio>(`/recordatorios/${id}`, datos));
  }
  borrarRecordatorio(id: number): Promise<Recordatorio> {
    return firstValueFrom(this.http.delete<Recordatorio>(`/recordatorios/${id}`));
  }
  completarRecordatorio(id: number): Promise<{ recordatorio: Recordatorio; siguiente: Recordatorio | null }> {
    return firstValueFrom(
      this.http.post<{ recordatorio: Recordatorio; siguiente: Recordatorio | null }>(
        `/recordatorios/${id}/completar`,
        {},
      ),
    );
  }
}
