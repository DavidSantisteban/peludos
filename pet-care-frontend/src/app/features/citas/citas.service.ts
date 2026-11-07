import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Cita, CitaContacto, Mensaje, ProfesionalPublico, Veterinaria } from './cita.models';
import { Mascota } from '../mascotas/mascota.models';

/**
 * API de citas + distribucion de mensajes por cita.
 * Contratos: app/routers/citas_veterinarias.py y mensajes.py.
 */
@Injectable({ providedIn: 'root' })
export class CitasService {
  private http = inject(HttpClient);

  // ---- datos para el form de nueva cita ----
  mascotas(): Promise<Mascota[]> {
    return firstValueFrom(this.http.get<Mascota[]>('/mascotas/me'));
  }
  veterinarias(): Promise<Veterinaria[]> {
    return firstValueFrom(this.http.get<Veterinaria[]>('/veterinarias'));
  }
  /** GET /profesionales: activos de todas las veterinarias; se filtra por sedde aqui. */
  profesionales(): Promise<ProfesionalPublico[]> {
    return firstValueFrom(this.http.get<ProfesionalPublico[]>('/profesionales'));
  }

  // ---- citas ----
  crear(datos: Omit<Cita, 'id_cita' | 'estado' | 'fecha_creacion'>): Promise<Cita> {
    return firstValueFrom(this.http.post<Cita>('/citas-veterinarias', datos));
  }
  listar(): Promise<Cita[]> {
    return firstValueFrom(this.http.get<Cita[]>('/citas-veterinarias'));
  }
  obtener(id: number): Promise<Cita> {
    return firstValueFrom(this.http.get<Cita>(`/citas-veterinarias/${id}`));
  }
  /** El cliente reprograma/edita via PATCH general (los estados los maneja el profesional). */
  actualizar(id: number, datos: Partial<Cita>): Promise<Cita> {
    return firstValueFrom(this.http.patch<Cita>(`/citas-veterinarias/${id}`, datos));
  }
  /** DELETE: cancelar (soft). */
  cancelar(id: number): Promise<Cita> {
    return firstValueFrom(this.http.delete<Cita>(`/citas-veterinarias/${id}`));
  }
  contactoDe(idCita: number): Promise<CitaContacto> {
    return firstValueFrom(this.http.get<CitaContacto>(`/citas-veterinarias/${idCita}/contacto`));
  }

  // ---- mensajes por cita ----
  /** GET /mensajes/cita/{id}: hilo completo (solo participantes). */
  conversacionDeCita(idCita: number): Promise<Mensaje[]> {
    return firstValueFrom(this.http.get<Mensaje[]>(`/mensajes/cita/${idCita}`));
  }
  enviar(idDestinatario: number, idCita: number, contenido: string): Promise<Mensaje> {
    return firstValueFrom(
      this.http.post<Mensaje>('/mensajes', {
        id_usuario_destinatario: idDestinatario,
        id_cita: idCita,
        contenido,
      }),
    );
  }
  marcarLeido(idMensaje: number): Promise<Mensaje> {
    return firstValueFrom(this.http.patch<Mensaje>(`/mensajes/${idMensaje}/leido`, {}));
  }
  /** GET /mensajes/no-leidos -> { no_leidos } para el badge. */
  noLeidos(): Promise<number> {
    return firstValueFrom(this.http.get<{ no_leidos: number }>('/mensajes/no-leidos')).then(
      (r) => r.no_leidos,
    );
  }
}
