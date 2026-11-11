import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Ficha del gestor (schemas/gestor_veterinaria.py GestorVeterinariaResponse).
 * La pedimos para saber nuestra veterinaria: todo el portal opera sobre ella. */
export interface FichaGestor {
  id_gestor: number;
  id_veterinaria: number;
  id_usuario?: number | null;
  nombre_completo: string;
  telefono?: string | null;
  correo_electronico?: string | null;
  activo: boolean;
}

/** Ficha del gestor autenticado. Contrato: app/routers/gestores_veterinaria.py
 * GET /gestores-veterinaria/me (404 si la cuenta no tiene ficha). */
@Injectable({ providedIn: 'root' })
export class GestorService {
  private http = inject(HttpClient);

  miFicha(): Promise<FichaGestor> {
    return firstValueFrom(this.http.get<FichaGestor>('/gestores-veterinaria/me'));
  }
}
