import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { MascotasService } from './mascota.service';
import { Mascota } from './mascota.models';
import { mensajeDeError } from '../../core/api-error';
import { AppIcon } from '../../shared/icon/icon';
import { IllustrationKind, PetIllustration } from '../../shared/pet-illustration/pet-illustration';

@Component({
  selector: 'app-mascotas',
  imports: [RouterLink, AppIcon, PetIllustration],
  templateUrl: './mascotas.html',
  styleUrl: './mascotas.css',
})
export class Mascotas {
  private mascotasService = inject(MascotasService);
  private router = inject(Router);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Mascota[]>([]);
  quitando = signal<number | null>(null); // id en proceso de baja

  constructor() {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      this.lista.set(await this.mascotasService.listar());
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar tus mascotas'));
    } finally {
      this.cargando.set(false);
    }
  }

  async darDeBaja(mascota: Mascota): Promise<void> {
    if (!confirm(`¿Dar de baja a ${mascota.nombre}? El registro queda en el sistema pero dejará de aparecer en el listado; no se puede reactivar desde la app.`)) {
      return;
    }
    this.quitando.set(mascota.id_mascota);
    try {
      await this.mascotasService.desactivar(mascota.id_mascota);
      this.lista.update((l) => l.filter((m) => m.id_mascota !== mascota.id_mascota));
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo dar de baja la mascota'));
    } finally {
      this.quitando.set(null);
    }
  }

  /** Edad legible a partir de la fecha de nacimiento. */
  edad(fechaNac: string): string {
    const nac = new Date(fechaNac + 'T00:00:00');
    const hoy = new Date();
    let meses = (hoy.getFullYear() - nac.getFullYear()) * 12 + (hoy.getMonth() - nac.getMonth());
    if (hoy.getDate() < nac.getDate()) meses--;
    if (meses < 0) meses = 0;
    const anios = Math.floor(meses / 12);
    const resto = meses % 12;
    if (anios === 0 && resto === 0) return 'recién nacida';
    if (anios === 0) return `${resto} ${resto === 1 ? 'mes' : 'meses'}`;
    if (resto === 0) return `${anios} ${anios === 1 ? 'año' : 'años'}`;
    return `${anios} ${anios === 1 ? 'año' : 'años'} y ${resto} m`;
  }

  async abrir(mascota: Mascota): Promise<void> {
    void this.router.navigate(['/mascotas', mascota.id_mascota]);
  }

  ilustracionDe(especie: string): IllustrationKind {
    const e = especie.trim().toLowerCase();
    if (e.includes('perro')) return 'dog';
    if (e.includes('gato')) return 'cat';
    return 'pet';
  }
}
