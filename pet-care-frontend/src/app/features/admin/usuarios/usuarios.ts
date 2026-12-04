import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AdminUsuariosService } from './usuarios.service';
import { Usuario } from '../../../core/auth.models';
import { AuthService } from '../../../core/auth.service';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';

@Component({
  selector: 'app-admin-usuarios',
  imports: [RouterLink, FormsModule, AppIcon],
  templateUrl: './usuarios.html',
  styleUrl: './usuarios.css',
})
export class AdminUsuarios implements OnInit {
  private service = inject(AdminUsuariosService);
  private auth = inject(AuthService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<Usuario[]>([]);

  filtroRol = signal<'todos' | 'cliente' | 'profesional' | 'gestor' | 'administrador'>('todos');
  filtroActivo = signal<'todos' | 'activos' | 'inactivos'>('todos');
  pagina = signal(0);
  readonly porPagina = 50;
  hayMas = signal(false);

  /** Roles que el backend deja asignar desde aqui (schemas/usuario.py):
   * profesional y gestor nacen con su ficha, no se cambian a mano. */
  rolesCambiables = ['cliente', 'administrador'];
  /** id de usuario con el menu de rol abierto. */
  rolAbierto = signal<number | null>(null);
  cambiando = signal<number | null>(null);
  avisos = signal<Record<number, { texto: string; error: boolean }>>({});

  miId = computed(() => this.auth.usuario()?.id_usuario ?? 0);

  visibles = computed(() =>
    this.lista().filter((u) => {
      if (this.filtroRol() !== 'todos' && u.rol !== this.filtroRol()) return false;
      const f = this.filtroActivo();
      if (f === 'activos' && !u.activo) return false;
      if (f === 'inactivos' && u.activo) return false;
      return true;
    }),
  );

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const filas = await this.service.listar({
        skip: this.pagina() * this.porPagina,
        limit: this.porPagina,
      });
      this.lista.set(filas);
      this.hayMas.set(filas.length === this.porPagina);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los usuarios'));
    } finally {
      this.cargando.set(false);
    }
  }

  irAPagina(nueva: number): void {
    if (nueva < 0) return;
    this.pagina.set(nueva);
    void this.cargar();
  }

  async cambiarActivo(u: Usuario): Promise<void> {
    if (this.cambiando() !== null) return;
    // desactivar corta el acceso: pide confirmacion; reactivar no
    if (u.activo && !confirm(`¿Desactivar la cuenta de ${u.nombre_completo} (${u.correo_electronico})? Ya no podrá iniciar sesión.`)) {
      return;
    }
    this.cambiando.set(u.id_usuario);
    try {
      const actualizado = await this.service.cambiarActivo(u.id_usuario, !u.activo);
      this.lista.update((l) => l.map((x) => (x.id_usuario === actualizado.id_usuario ? actualizado : x)));
      this.mostrarAviso(u.id_usuario, actualizado.activo ? 'Cuenta activada' : 'Cuenta desactivada', false);
    } catch (err) {
      this.mostrarAviso(u.id_usuario, mensajeDeError(err, 'No se pudo cambiar el estado'), true);
    } finally {
      this.cambiando.set(null);
    }
  }

  async cambiarRol(u: Usuario, rol: string): Promise<void> {
    if (u.rol === rol) {
      this.rolAbierto.set(null);
      return;
    }
    if (this.cambiando() !== null) return;
    this.cambiando.set(u.id_usuario);
    try {
      const actualizado = await this.service.cambiarRol(u.id_usuario, rol);
      this.lista.update((l) => l.map((x) => (x.id_usuario === actualizado.id_usuario ? actualizado : x)));
      // si el admin se cambio el rol a si mismo, la sesion debe reflejarlo
      this.auth.sincronizarUsuario(actualizado);
      this.mostrarAviso(u.id_usuario, `Rol cambiado a ${rol}`, false);
    } catch (err) {
      this.mostrarAviso(u.id_usuario, mensajeDeError(err, 'No se pudo cambiar el rol'), true);
    } finally {
      this.cambiando.set(null);
      this.rolAbierto.set(null);
    }
  }

  toggleRol(id: number): void {
    this.rolAbierto.set(this.rolAbierto() === id ? null : id);
  }

  private mostrarAviso(id: number, texto: string, esError: boolean): void {
    this.avisos.update((a) => ({ ...a, [id]: { texto, error: esError } }));
    setTimeout(() => {
      this.avisos.update((a) => {
        const copia = { ...a };
        delete copia[id];
        return copia;
      });
    }, 3500);
  }
}
