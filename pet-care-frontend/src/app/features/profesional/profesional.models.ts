/** Ficha profesional (schemas/profesional.py ProfesionalResponse, desde GET /profesionales/me). */
export interface ProfesionalPerfil {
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
