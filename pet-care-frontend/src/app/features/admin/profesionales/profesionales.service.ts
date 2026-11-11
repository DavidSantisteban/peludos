import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Ficha de profesional (schemas/profesional.py ProfesionalResponse). */
export interface FichaProfesional {
  id_profesional: number;
  id_veterinaria: number;
  id_usuario?: number | null;
  nombre_completo: string;
  especialidad: string;
  numero_registro_profesional: string;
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

/** Payload de ficha (ProfesionalCreate/ProfesionalUpdate). */
export interface FichaProfesionalDatos {
  id_veterinaria: number;
  nombre_completo: string;
  especialidad: string;
  numero_registro_profesional: string;
  telefono?: string;
  correo_electronico?: string;
}

/**
 * Gestion de fichas de profesionales (solo admin). Contratos:
 * app/routers/profesionales.py.
 */
@Injectable({ providedIn: 'root' })
export class AdminProfesionalesService {
  private http = inject(HttpClient);

  /** GET /profesionales: fichas activas de todas las veterinarias. */
  listar(): Promise<FichaProfesional[]> {
    return firstValueFrom(this.http.get<FichaProfesional[]>('/profesionales'));
  }

  /** POST /profesionales: nueva ficha (sin cuenta). */
  crear(datos: FichaProfesionalDatos): Promise<FichaProfesional> {
    return firstValueFrom(this.http.post<FichaProfesional>('/profesionales', datos));
  }

  /** PATCH /profesionales/{id}: editar campos de la ficha. */
  editar(id: number, cambios: Partial<FichaProfesionalDatos>): Promise<FichaProfesional> {
    return firstValueFrom(this.http.patch<FichaProfesional>(`/profesionales/${id}`, cambios));
  }

  /** DELETE /profesionales/{id}: baja logica de ficha (+ cuenta vinculada). */
  desactivar(id: number): Promise<FichaProfesional> {
    return firstValueFrom(this.http.delete<FichaProfesional>(`/profesionales/${id}`));
  }

  /** POST /profesionales/{id}/cuenta: crea la cuenta de login (rol profesional). */
  crearCuenta(id: number, correo: string, contrasena: string): Promise<FichaProfesional> {
    return firstValueFrom(
      this.http.post<FichaProfesional>(`/profesionales/${id}/cuenta`, {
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
