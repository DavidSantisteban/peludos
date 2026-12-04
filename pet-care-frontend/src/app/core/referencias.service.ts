import { Injectable, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** veterinarias (routers/veterinarias.py VeterinariaResponse): solo lo que
 * muestran las fichas. */
interface VeterinariaRef {
  id_veterinaria: number;
  nombre_comercial: string;
}

/** profesionales (routers/profesionales.py ProfesionalResponse): idem. */
interface ProfesionalRef {
  id_profesional: number;
  nombre_completo: string;
}

/** Nombres de veterinarias y profesionales para las fichas de citas. Los
 * listados de citas solo traen IDs, asi que el cliente ve "Veterinaria #1"
 * sin saber a quien va a atender. Esta clase carga GET /veterinarias y
 * GET /profesionales una sola vez (cualquier usuario autenticado puede
 * leerlos) y expone id -> nombre. Si un registro no esta en la lista
 * (ej: profesional desactivado) se muestra el fallback "#N": la referencia
 * nunca desaparece. */
@Injectable({ providedIn: 'root' })
export class ReferenciasService {
  private http = inject(HttpClient);

  private vets = signal(new Map<number, string>());
  private pros = signal(new Map<number, string>());
  /** promesa compartida: varios componentes pueden pedir la carga y solo
   * se descarga una vez. Si falla se limpia para permitir reintento. */
  private carga?: Promise<void>;

  /** Descarga los listados; las llamadas posteriores no piden nada. */
  async asegurar(): Promise<void> {
    if (this.carga) return this.carga;
    this.carga = (async () => {
      const [vets, pros] = await Promise.all([
        firstValueFrom(this.http.get<VeterinariaRef[]>('/veterinarias')),
        firstValueFrom(this.http.get<ProfesionalRef[]>('/profesionales')),
      ]);
      this.vets.set(new Map(vets.map((v) => [v.id_veterinaria, v.nombre_comercial])));
      this.pros.set(new Map(pros.map((p) => [p.id_profesional, p.nombre_completo])));
    })();
    try {
      await this.carga;
    } catch {
      // sin nombres quedan los fallbacks "#N"; el proximo uso reintenta.
      this.carga = undefined;
    }
  }

  /** Limpia la cache (al cerrar sesion o tras crear/editar clinicas o personal). */
  limpiar(): void {
    this.carga = undefined;
    this.vets.set(new Map());
    this.pros.set(new Map());
  }

  /** Nombre de la veterinaria por id, o "Veterinaria #N" si no esta. */
  nombreVeterinaria(id: number): string {
    return this.vets().get(id) ?? `Veterinaria #${id}`;
  }

  /** Nombre del profesional por id, o "Profesional #N" si no esta. */
  nombreProfesional(id: number): string {
    return this.pros().get(id) ?? `Profesional #${id}`;
  }
}
