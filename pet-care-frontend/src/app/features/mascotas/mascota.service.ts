import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Mascota, MascotaPayload } from './mascota.models';

/**
 * API del módulo mascotas (contrato: app/routers/mascotas.py).
 * Todas las rutas responden solo con mascotas del usuario autenticado,
 * el Authorization: Bearer lo agrega auth.interceptor.
 */
@Injectable({ providedIn: 'root' })
export class MascotasService {
  private http = inject(HttpClient);

  /** GET /mascotas/me: mascotas activas del usuario. */
  listar(): Promise<Mascota[]> {
    return firstValueFrom(this.http.get<Mascota[]>('/mascotas/me'));
  }

  /** GET /mascotas/{id}. */
  obtener(id: number): Promise<Mascota> {
    return firstValueFrom(this.http.get<Mascota>(`/mascotas/${id}`));
  }

  /** POST /mascotas -> 201. */
  crear(datos: MascotaPayload): Promise<Mascota> {
    return firstValueFrom(this.http.post<Mascota>('/mascotas', datos));
  }

  /** PATCH /mascotas/{id}. */
  actualizar(id: number, datos: MascotaPayload): Promise<Mascota> {
    return firstValueFrom(this.http.patch<Mascota>(`/mascotas/${id}`, datos));
  }

  /** DELETE /mascotas/{id}: desactiva (soft delete), no borra físicamente. */
  desactivar(id: number): Promise<Mascota> {
    return firstValueFrom(this.http.delete<Mascota>(`/mascotas/${id}`));
  }
}
