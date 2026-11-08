import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AdminProfesionalesService, FichaProfesional, FichaProfesionalDatos } from './profesionales.service';
import { mensajeDeError } from '../../../core/api-error';

@Component({
  selector: 'app-admin-profesionales',
  imports: [RouterLink, FormsModule],
  templateUrl: './profesionales.html',
  styleUrl: './profesionales.css',
})
export class AdminProfesionales implements OnInit {
  private service = inject(AdminProfesionalesService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<FichaProfesional[]>([]);
  veterinarias = signal<{ id_veterinaria: number; nombre_comercial: string }[]>([]);

  /** null = modal cerrado; 'nueva' = alta; numero = edicion de esa ficha. */
  modal = signal<'nueva' | number | null>(null);
  /** id de ficha con el bloque de crear-cuenta abierto. */
  cuentaAbierta = signal<number | null>(null);

  // datos del modal de ficha
  idVeterinaria = 1;
  nombre = '';
  especialidad = '';
  numeroRegistro = '';
  telefono = '';
  correo = '';
  guardando = signal(false);
  errorModal = signal<string | null>(null);

  // datos del bloque de crear cuenta
  cuentaCorreo = '';
  cuentaClave = '';
  cuentaError = signal<string | null>(null);

  nombreVeterinaria(id: number): string {
    return this.veterinarias().find((v) => v.id_veterinaria === id)?.nombre_comercial ?? `Vet #${id}`;
  }

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const [fichas, vets] = await Promise.all([this.service.listar(), this.service.veterinarias()]);
      this.lista.set(fichas);
      this.veterinarias.set(vets);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los profesionales'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirNueva(): void {
    this.modal.set('nueva');
    this.errorModal.set(null);
  }

  abrirEdicion(f: FichaProfesional): void {
    this.modal.set(f.id_profesional);
    this.errorModal.set(null);
    this.idVeterinaria = f.id_veterinaria;
    this.nombre = f.nombre_completo;
    this.especialidad = f.especialidad;
    this.numeroRegistro = f.numero_registro_profesional;
    this.telefono = f.telefono ?? '';
    this.correo = f.correo_electronico ?? '';
  }

  cerrarModal(): void {
    this.modal.set(null);
  }

  async guardarFicha(): Promise<void> {
    this.errorModal.set(null);
    if (!this.nombre.trim() || !this.especialidad.trim() || !this.numeroRegistro.trim()) {
      this.errorModal.set('Nombre, especialidad y número de registro son obligatorios');
      return;
    }
    const datos: FichaProfesionalDatos = {
      id_veterinaria: this.idVeterinaria,
      nombre_completo: this.nombre.trim(),
      especialidad: this.especialidad.trim(),
      numero_registro_profesional: this.numeroRegistro.trim(),
      ...(this.telefono.trim() ? { telefono: this.telefono.trim() } : {}),
      ...(this.correo.trim() ? { correo_electronico: this.correo.trim() } : {}),
    };
    this.guardando.set(true);
    const modo = this.modal();
    try {
      if (modo === 'nueva') {
        await this.service.crear(datos);
      } else if (typeof modo === 'number') {
        await this.service.editar(modo, datos);
      }
      this.cerrarModal();
      await this.cargar();
    } catch (err) {
      this.errorModal.set(mensajeDeError(err, 'No se pudo guardar la ficha'));
    } finally {
      this.guardando.set(false);
    }
  }

  toggleCuenta(id: number): void {
    this.cuentaAbierta.set(this.cuentaAbierta() === id ? null : id);
    this.cuentaError.set(null);
    this.cuentaCorreo = '';
    this.cuentaClave = '';
  }

  async crearCuenta(f: FichaProfesional): Promise<void> {
    this.cuentaError.set(null);
    if (!this.cuentaCorreo.trim() || this.cuentaClave.length < 8) {
      this.cuentaError.set('Correo válido y contraseña de al menos 8 caracteres');
      return;
    }
    this.guardando.set(true);
    try {
      await this.service.crearCuenta(f.id_profesional, this.cuentaCorreo.trim(), this.cuentaClave);
      this.cuentaAbierta.set(null);
      await this.cargar();
    } catch (err) {
      this.cuentaError.set(mensajeDeError(err, 'No se pudo crear la cuenta'));
    } finally {
      this.guardando.set(false);
    }
  }

  async desactivar(f: FichaProfesional): Promise<void> {
    if (!confirm(`¿Desactivar la ficha de ${f.nombre_completo}? Su cuenta de login también quedará inactiva.`)) return;
    try {
      await this.service.desactivar(f.id_profesional);
      await this.cargar();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo desactivar la ficha'));
    }
  }
}
