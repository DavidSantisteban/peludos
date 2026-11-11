/** Usuario tal como lo devuelve el backend (app/schemas/usuario.py UsuarioResponse). */
export interface Usuario {
  id_usuario: number;
  nombre_completo: string;
  correo_electronico: string;
  telefono: string | null;
  direccion: string | null;
  rol: 'cliente' | 'profesional' | 'gestor' | 'administrador';
  activo: boolean;
  fecha_registro: string;
}

/** Payload de registro: UsuarioCreate (contrasena solo de entrada). */
export interface RegistroPayload {
  nombre_completo: string;
  correo_electronico: string;
  telefono?: string;
  direccion?: string;
  contrasena: string;
}

/** Login usa form-data (OAuth2PasswordRequestForm): username = correo. */
export interface LoginPayload {
  username: string;
  password: string;
}

/** POST /auth/login devuelve un Token. */
export interface TokenResponse {
  access_token: string;
  token_type: string;
}
