import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Ficha de gestor (schemas/gestor_veterinaria.py GestorVeterinariaResponse). */
export interface FichaGestor {
  id_gestor: number;
  id_veterinaria: number;
  id_usuario?: number | null;
  nombre_completo: string;
  telefono?: string | null;
  correo_electronico?: string | null;
  activo: boolean;
}

/** Veterinaria GET /veterinarias (para el select del form). */
export interface VeterinariaOption {
  id_veterinaria: number;
  nombre_comercial: string;
  activo?: boolean;
}

/** Payload de GestorVeterinariaCreate/GestorVeterinariaUpdate. */
export interface FichaGestorDatos {
  id_veterinaria: number;
  nombre_completo: string;
  telefono?: string;
  correo_electronico?: string;
}

/** Gestion de fichas de gestores (solo admin). Contratos:
 * app/routers/gestores_veterinaria.py: el admin crea fichas y cuentas
 * (rol 'gestor'); el gestor opera despues su clinica. */
@Injectable({ providedIn: 'root' })
export class AdminGestoresService {
  private http = inject(HttpClient);

  /** GET /gestores-veterinaria: fichas activas de todas las veterinarias. */
  listar(): Promise<FichaGestor[]> {
    return firstValueFrom(this.http.get<FichaGestor[]>('/gestores-veterinaria'));
  }

  /** POST /gestores-veterinaria: nueva ficha (sin cuenta). */
  crear(datos: FichaGestorDatos): Promise<FichaGestor> {
    return firstValueFrom(this.http.post<FichaGestor>('/gestores-veterinaria', datos));
  }

  /** PATCH /gestores-veterinaria/{id}: editar campos de la ficha. */
  editar(id: number, cambios: Partial<FichaGestorDatos>): Promise<FichaGestor> {
    return firstValueFrom(this.http.patch<FichaGestor>(`/gestores-veterinaria/${id}`, cambios));
  }

  /** DELETE /gestores-veterinaria/{id}: baja logica de ficha (+ cuenta vinculada). */
  desactivar(id: number): Promise<FichaGestor> {
    return firstValueFrom(this.http.delete<FichaGestor>(`/gestores-veterinaria/${id}`));
  }

  /** POST /gestores-veterinaria/{id}/cuenta: crea la cuenta de login (rol gestor). */
  crearCuenta(id: number, correo: string, contrasena: string): Promise<FichaGestor> {
    return firstValueFrom(
      this.http.post<FichaGestor>(`/gestores-veterinaria/${id}/cuenta`, {
        correo_electronico: correo,
        contrasena,
      }),
    );
  }

  /** GET /veterinarias: para el select del form. */
  veterinarias(): Promise<VeterinariaOption[]> {
    return firstValueFrom(this.http.get<VeterinariaOption[]>('/veterinarias'));
  }
}
