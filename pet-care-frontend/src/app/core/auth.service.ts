import { Injectable, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Usuario, RegistroPayload, TokenResponse } from './auth.models';
import { ReferenciasService } from './referencias.service';

const TOKEN_KEY = 'peludos_token';

/**
 * Sesion de usuario con signals.
 *
 * El token vive en localStorage (sobrevive recargas); el perfil se
 * re-hidrata con GET /usuarios/me cuando hay token pero no usuario.
 * `rol` es la fuente de verdad del adminGuard: GET /usuarios/me -> campo rol.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private refs = inject(ReferenciasService);
  private readonly api = ''; // apiPrefixInterceptor antepone /api

  private tokenSignal = signal<string | null>(localStorage.getItem(TOKEN_KEY));
  private usuarioSignal = signal<Usuario | null>(null);

  /** Solo lectura para componentes y guards. */
  readonly usuario = this.usuarioSignal.asReadonly();
  readonly token = this.tokenSignal.asReadonly();

  readonly estaLogueado = computed(() => this.tokenSignal() !== null && this.usuarioSignal() !== null);
  readonly esAdmin = computed(() => this.usuarioSignal()?.rol === 'administrador');
  readonly esProfesional = computed(() => this.usuarioSignal()?.rol === 'profesional');
  readonly esGestor = computed(() => this.usuarioSignal()?.rol === 'gestor');
  readonly esCliente = computed(() => this.usuarioSignal()?.rol === 'cliente');

  /** POST /auth/login (form-data); guarda el token y carga el perfil. */
  async login(correo: string, contrasena: string): Promise<Usuario> {
    const body = new URLSearchParams({ username: correo, password: contrasena });
    const res = await firstValueFrom(
      this.http.post<TokenResponse>(`${this.api}/auth/login`, body.toString(), {
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      }),
    );
    this.guardarToken(res.access_token);
    this.usuarioSignal.set(null); // el perfil se carga en loadUsuario
    return this.loadUsuario();
  }

  /** POST /auth/register (JSON) y, si va bien, login automatico. */
  async registrar(datos: RegistroPayload): Promise<Usuario> {
    await firstValueFrom(this.http.post<Usuario>(`${this.api}/auth/register`, datos));
    return this.login(datos.correo_electronico, datos.contrasena);
  }

  /** GET /usuarios/me: re-hidrata el perfil usando el token guardado. */
  async loadUsuario(): Promise<Usuario> {
    const usuario = await firstValueFrom(this.http.get<Usuario>(`${this.api}/usuarios/me`));
    this.usuarioSignal.set(usuario);
    return usuario;
  }

  /** Sincroniza el perfil en sesion tras un cambio propio (ej: cambio de rol en el panel). */
  sincronizarUsuario(usuario: Usuario): void {
    if (usuario.id_usuario === this.usuarioSignal()?.id_usuario) {
      this.usuarioSignal.set(usuario);
    }
  }

  logout(): void {
    localStorage.removeItem(TOKEN_KEY);
    this.tokenSignal.set(null);
    this.usuarioSignal.set(null);
    this.refs.limpiar();
  }

  private guardarToken(token: string): void {
    localStorage.setItem(TOKEN_KEY, token);
    this.tokenSignal.set(token);
  }
}
