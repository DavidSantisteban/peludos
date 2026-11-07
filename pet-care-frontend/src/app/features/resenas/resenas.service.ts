import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Resena } from './resenas.models';

/**
 * API de resenas. Contratos: app/routers/resenas.py.
 * El backend no tiene "mis resenas": solo listado por veterinariania.
 * El POST recalcula calificacion_promedio de la veterinaria.
 */
@Injectable({ providedIn: 'root' })
export class ResenasService {
  private http = inject(HttpClient);

  /** POST /resenas: calificacion 1-5, id_pedido opcional (debe ser propio y de esa vet). */
  crear(idVeterinaria: number, calificacion: number, comentario?: string, idPedido?: number): Promise<Resena> {
    return firstValueFrom(
      this.http.post<Resena>('/resenas', {
        id_veterinaria: idVeterinaria,
        calificacion,
        ...(comentario?.trim() ? { comentario: comentario.trim() } : {}),
        ...(idPedido ? { id_pedido: idPedido } : {}),
      }),
    );
  }

  /** GET /resenas/veterinaria/{id}: resenas activas, mas nuevas primero. */
  porVeterinaria(idVeterinaria: number): Promise<Resena[]> {
    return firstValueFrom(this.http.get<Resena[]>(`/resenas/veterinaria/${idVeterinaria}`));
  }

  /** PATCH /resenas/{id}: calificacion y/o comentario (solo propias). */
  actualizar(idResena: number, cambios: { calificacion?: number; comentario?: string }): Promise<Resena> {
    return firstValueFrom(this.http.patch<Resena>(`/resenas/${idResena}`, cambios));
  }

  /** DELETE /resenas/{id}: baja logica (solo propias). Devuelve la resena inactiva. */
  quitar(idResena: number): Promise<Resena> {
    return firstValueFrom(this.http.delete<Resena>(`/resenas/${idResena}`));
  }
}
