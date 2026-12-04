import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AdminVeterinariasService, VeterinariaAdmin, VeterinariaDatos } from './veterinarias.service';
import { ReferenciasService } from '../../../core/referencias.service';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-admin-veterinarias',
  imports: [RouterLink, FormsModule, AppIcon],
  templateUrl: './veterinarias.html',
  styleUrl: './veterinarias.css',
})
export class AdminVeterinarias implements OnInit {
  private service = inject(AdminVeterinariasService);
  private refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<VeterinariaAdmin[]>([]);

  /** null = cerrado; 'nueva' = alta; numero = edicion. */
  modal = signal<'nueva' | number | null>(null);
  guardando = signal(false);
  errorModal = signal<string | null>(null);

  nombre = '';
  direccion = '';
  telefono = '';
  correo = '';
  horario = '';
  latitud = '';
  longitud = '';

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      this.lista.set(await this.service.listar());
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar las veterinarias'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirNueva(): void {
    this.nombre = '';
    this.direccion = '';
    this.telefono = '';
    this.correo = '';
    this.horario = '';
    this.latitud = '';
    this.longitud = '';
    this.errorModal.set(null);
    this.modal.set('nueva');
  }

  abrirEdicion(v: VeterinariaAdmin): void {
    this.modal.set(v.id_veterinaria);
    this.errorModal.set(null);
    this.nombre = v.nombre_comercial;
    this.direccion = v.direccion;
    this.telefono = v.telefono;
    this.correo = v.correo_electronico ?? '';
    this.horario = v.horario_atencion ?? '';
    this.latitud = v.latitud != null ? String(v.latitud) : '';
    this.longitud = v.longitud != null ? String(v.longitud) : '';
  }

  cerrarModal(): void {
    this.modal.set(null);
  }

  async guardar(): Promise<void> {
    this.errorModal.set(null);
    if (!this.nombre.trim() || !this.direccion.trim() || !this.telefono.trim()) {
      this.errorModal.set('Nombre, dirección y teléfono son obligatorios');
      return;
    }
    const datos: VeterinariaDatos = {
      nombre_comercial: this.nombre.trim(),
      direccion: this.direccion.trim(),
      telefono: this.telefono.trim(),
      ...(this.correo.trim() ? { correo_electronico: this.correo.trim() } : {}),
      ...(this.horario.trim() ? { horario_atencion: this.horario.trim() } : {}),
      ...(this.latitud.trim() ? { latitud: this.latitud.trim() } : {}),
      ...(this.longitud.trim() ? { longitud: this.longitud.trim() } : {}),
    };
    this.guardando.set(true);
    const modo = this.modal();
    try {
      if (modo === 'nueva') {
        await this.service.crear(datos);
      } else if (typeof modo === 'number') {
        await this.service.editar(modo, datos);
      }
      this.refs.limpiar();
      this.cerrarModal();
      await this.cargar();
    } catch (err) {
      this.errorModal.set(mensajeDeError(err, 'No se pudo guardar la veterinaria'));
    } finally {
      this.guardando.set(false);
    }
  }

  async desactivar(v: VeterinariaAdmin): Promise<void> {
    if (!confirm(`¿Desactivar ${v.nombre_comercial}? Ya no aparecerá y no es reactivable desde el panel.`)) return;
    try {
      await this.service.desactivar(v.id_veterinaria);
      this.refs.limpiar();
      await this.cargar();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo desactivar'));
    }
  }
}
