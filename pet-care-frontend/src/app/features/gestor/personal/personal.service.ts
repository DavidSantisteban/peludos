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

/** Payload de ProfesionalCreate/ProfesionalUpdate. El id_veterinaria lo
 * fija la pagina con la veterinaria de la ficha del gestor: el backend
 * rechaza (400) cualquier valor distinto. */
export interface FichaProfesionalDatos {
  id_veterinaria: number;
  nombre_completo: string;
  especialidad: string;
  numero_registro_profesional: string;
  telefono?: string;
  correo_electronico?: string;
}

/** Personal de la clinica. Contratos: app/routers/profesionales.py (F3):
 * el gestor de la veterinaria es quien contrata; otro gestor recibe
 * 400 (create) o 404 (patch/delete/cuenta). GET es publico entre
 * autenticados, la pagina filtra por su veterinaria. */
@Injectable({ providedIn: 'root' })
export class PersonalService {
  private http = inject(HttpClient);

  listar(): Promise<FichaProfesional[]> {
    return firstValueFrom(this.http.get<FichaProfesional[]>('/profesionales'));
  }

  crear(datos: FichaProfesionalDatos): Promise<FichaProfesional> {
    return firstValueFrom(this.http.post<FichaProfesional>('/profesionales', datos));
  }

  editar(id: number, cambios: Partial<FichaProfesionalDatos>): Promise<FichaProfesional> {
    return firstValueFrom(this.http.patch<FichaProfesional>(`/profesionales/${id}`, cambios));
  }

  desactivar(id: number): Promise<FichaProfesional> {
    return firstValueFrom(this.http.delete<FichaProfesional>(`/profesionales/${id}`));
  }

  crearCuenta(id: number, correo: string, contrasena: string): Promise<FichaProfesional> {
    return firstValueFrom(
      this.http.post<FichaProfesional>(`/profesionales/${id}/cuenta`, {
        correo_electronico: correo,
        contrasena,
      }),
    );
  }
}
