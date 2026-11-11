/** Mascota tal como la devuelve el backend (schemas/mascota.py MascotaResponse). */
export interface Mascota {
  id_mascota: number;
  id_usuario: number;
  nombre: string;
  especie: string;
  raza: string;
  sexo: 'macho' | 'hembra' | string;
  fecha_nacimiento: string; // YYYY-MM-DD
  peso_kg: number | string; // Decimal serializado
  color_mascota: string;
  numero_chip: string | null; // 15 caracteres
  foto_url: string | null;
  alergias: string | null;
  condiciones_medicas: string | null;
  activo: boolean;
}

/** Cuerpo de POST /mascotas y PATCH /mascotas/{id} (los opcionales solo si hay valor). */
export interface MascotaPayload {
  nombre: string;
  especie: string;
  raza: string;
  sexo: string;
  fecha_nacimiento: string;
  peso_kg: number;
  color_mascota: string;
  numero_chip?: string;
  foto_url?: string;
  alergias?: string;
  condiciones_medicas?: string;
}
