/** Vacuna (schemas/vacuna.py VacunaResponse). Incluye id_mascota: el backend
 * lista TODAS las del usuario y el frontend filtra por mascota. */
export interface Vacuna {
  id_vacuna?: number;
  id_mascota: number;
  id_recordatorio?: number | null;
  nombre_vacuna: string;
  fecha_aplicacion: string; // YYYY-MM-DD
  fecha_proxima_dosis?: string | null;
  numero_dosis: number; // >= 1
  lote?: string | null;
  veterinario_nombre?: string | null;
}

/** Medicamento (schemas/medicamento.py). El backend lista solo los "activos". */
export interface Medicamento {
  id_medicamento?: number;
  id_mascota: number;
  id_recordatorio?: number | null;
  nombre_medicamento: string;
  dosis?: string | null;
  unidad_medida?: string | null;
  frecuencia_administracion?: string | null;
  fecha_inicio: string; // YYYY-MM-DD
  fecha_fin?: string | null; // >= fecha_inicio
  observaciones?: string | null;
}

/** Recordatorio (schemas/recordatorio.py). fecha_programada es datetime ISO
 * y no puede estar en el pasado. tipo es texto libre (max 30). */
export interface Recordatorio {
  id_recordatorio?: number;
  id_mascota: number;
  titulo: string;
  descripcion?: string | null;
  tipo: string;
  fecha_programada: string; // ISO 8601
  frecuencia?: string | null; // 'unica' | 'diaria' | 'semanal' | 'mensual' | 'anual'
  notificado?: boolean;
  fecha_notificacion?: string | null;
}
