/** Cita (schemas/cita_veterinaria.py CitaVeterinariaResponse). */
export interface Cita {
  id_cita: number;
  id_mascota: number;
  id_profesional: number;
  id_veterinaria: number;
  fecha_cita: string; // ISO datetime
  motivo: string;
  estado: 'programada' | 'confirmada' | 'completada' | 'cancelada' | string;
  notas?: string | null;
  fecha_creacion: string;
  /** nombre de la mascota, resuelto por el backend (column_property);
   * puede faltar en respuestas viejas o mocks. */
  mascota_nombre?: string | null;
}

/** GET /citas-veterinarias/{id}/contacto (CitaContactoResponse).
 * id_usuario_profesional puede ser null si el admin aun no creo la cuenta. */
export interface CitaContacto {
  id_cita: number;
  id_usuario_cliente: number;
  id_usuario_profesional: number | null;
  id_profesional: number;
  id_veterinaria: number;
}

/** Mensaje (schemas/mensaje.py MensajeResponse). */
export interface Mensaje {
  id_mensaje: number;
  id_usuario_remitente: number;
  id_usuario_destinatario: number;
  id_cita?: number | null;
  contenido: string;
  leido: boolean;
  fecha_envio: string;
}

/** Veterinaria (respuesta GET /veterinarias). */
export interface Veterinaria {
  id_veterinaria: number;
  nombre_comercial: string;
  direccion: string;
  telefono: string;
  correo_electronico?: string | null;
  activo?: boolean;
}

/** Profesional (respuesta GET /profesionales). */
export interface ProfesionalPublico {
  id_profesional: number;
  id_veterinaria: number;
  nombre_completo: string;
  matricula?: string | null;
  especialidad?: string | null;
  activo?: boolean;
}
