import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';
import { Usuario } from '../../../core/auth.models';

/**
 * Gestion de usuarios para el panel admin. Contratos: app/routers/usuarios.py.
 * GET /usuarios solo es accesible con rol administrador.
 */
@Injectable({ providedIn: 'root' })
export class AdminUsuariosService {
  private http = inject(HttpClient);

  /** GET /usuarios con filtros opcionales (rol, activo) y paginacion. */
  listar(filtros: { rol?: string; activo?: boolean; skip?: number; limit?: number } = {}): Promise<Usuario[]> {
    let params = new HttpParams();
    if (filtros.rol) params = params.set('rol', filtros.rol);
    if (filtros.activo !== undefined) params = params.set('activo', String(filtros.activo));
    if (filtros.skip) params = params.set('skip', String(filtros.skip));
    params = params.set('limit', String(filtros.limit ?? 100));
    return firstValueFrom(this.http.get<Usuario[]>('/usuarios', { params }));
  }

  /** PATCH /usuarios/{id}/activo: activar/desactivar cuenta. */
  cambiarActivo(id: number, activo: boolean): Promise<Usuario> {
    return firstValueFrom(
      this.http.patch<Usuario>(`/usuarios/${id}/activo`, { activo }),
    );
  }

  /** PATCH /usuarios/{id}/rol: promover a admin o devolver a cliente. */
  cambiarRol(id: number, rol: string): Promise<Usuario> {
    return firstValueFrom(
      this.http.patch<Usuario>(`/usuarios/${id}/rol`, { rol }),
    );
  }
}
