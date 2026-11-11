import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Veterinaria (GET /veterinarias / VeterinariaResponse). */
export interface VeterinariaAdmin {
  id_veterinaria: number;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  correo_electronico?: string | null;
  horario_atencion?: string | null;
  latitud?: string | null;
  longitud?: string | null;
  calificacion_promedio?: string | null;
  activo?: boolean;
}

/** Payload de VeterinariaCreate / VeterinariaUpdate. */
export interface VeterinariaDatos {
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  correo_electronico?: string;
  horario_atencion?: string;
  latitud?: string;
  longitud?: string;
}

/** Gestion de veterinarias (solo admin). Contrato: app/routers/veterinarias.py.
 *  GET lista solo activas; las desactivadas no son reactivables via PATCH. */
@Injectable({ providedIn: 'root' })
export class AdminVeterinariasService {
  private http = inject(HttpClient);

  listar(): Promise<VeterinariaAdmin[]> {
    return firstValueFrom(this.http.get<VeterinariaAdmin[]>('/veterinarias'));
  }

  crear(datos: VeterinariaDatos): Promise<VeterinariaAdmin> {
    return firstValueFrom(this.http.post<VeterinariaAdmin>('/veterinarias', datos));
  }

  editar(id: number, cambios: Partial<VeterinariaDatos>): Promise<VeterinariaAdmin> {
    return firstValueFrom(this.http.patch<VeterinariaAdmin>(`/veterinarias/${id}`, cambios));
  }

  desactivar(id: number): Promise<VeterinariaAdmin> {
    return firstValueFrom(this.http.delete<VeterinariaAdmin>(`/veterinarias/${id}`));
  }
}
