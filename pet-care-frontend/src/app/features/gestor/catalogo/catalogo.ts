import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { GestorService, FichaGestor } from '../gestor.service';
import { CatalogoService, Producto, ProductoDatos } from './catalogo.service';
import { ReferenciasService } from '../../../core/referencias.service';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';
import { PetIllustration } from '../../../shared/pet-illustration/pet-illustration';

/** Catalogo de la clinica del gestor. */
@Component({
  selector: 'app-catalogo-clinica',
  imports: [RouterLink, FormsModule, AppIcon, PetIllustration],
  templateUrl: './catalogo.html',
  styleUrl: './catalogo.css',
})
export class CatalogoClinica implements OnInit {
  private gestorService = inject(GestorService);
  private service = inject(CatalogoService);
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  ficha = signal<FichaGestor | null>(null);
  lista = signal<Producto[]>([]);

  modal = signal<'nueva' | number | null>(null);
  guardando = signal(false);
  errorModal = signal<string | null>(null);

  nombre = '';
  descripcion = '';
  categoria = '';
  precioCompra = '';
  precioVenta = '';
  stock = 1;
  unidad = '';
  imagen = '';

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombre de la veterinaria para el encabezado
      const ficha = await this.gestorService.miFicha();
      const productos = await this.service.listar();
      this.ficha.set(ficha);
      this.lista.set(productos.filter((p) => p.id_veterinaria === ficha.id_veterinaria));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar tu catálogo'));
    } finally {
      this.cargando.set(false);
    }
  }

  abrirNueva(): void {
    this.nombre = '';
    this.descripcion = '';
    this.categoria = '';
    this.precioCompra = '';
    this.precioVenta = '';
    this.stock = 1;
    this.unidad = '';
    this.imagen = '';
    this.errorModal.set(null);
    this.modal.set('nueva');
  }

  abrirEdicion(p: Producto): void {
    this.modal.set(p.id_producto);
    this.errorModal.set(null);
    this.nombre = p.nombre_producto;
    this.descripcion = p.descripcion ?? '';
    this.categoria = p.categoria ?? '';
    this.precioCompra = String(p.precio_compra);
    this.precioVenta = String(p.precio_venta);
    this.stock = p.stock;
    this.unidad = p.unidad_medida ?? '';
    this.imagen = p.imagen_url ?? '';
  }

  cerrarModal(): void {
    this.modal.set(null);
  }

  async guardar(): Promise<void> {
    this.errorModal.set(null);
    if (!this.nombre.trim()) {
      this.errorModal.set('El nombre es obligatorio');
      return;
    }
    const precioC = Number(this.precioCompra);
    const precioV = Number(this.precioVenta);
    if (Number.isNaN(precioC) || Number.isNaN(precioV) || precioC < 0 || precioV < 0) {
      this.errorModal.set('Los precios deben ser números mayores o iguales a 0');
      return;
    }
    if (!Number.isInteger(this.stock) || this.stock < 0) {
      this.errorModal.set('El stock debe ser un entero mayor o igual a 0');
      return;
    }
    const ficha = this.ficha();
    if (!ficha) return;
    const datos: ProductoDatos = {
      id_veterinaria: ficha.id_veterinaria,
      nombre_producto: this.nombre.trim(),
      ...(this.descripcion.trim() ? { descripcion: this.descripcion.trim() } : {}),
      ...(this.categoria.trim() ? { categoria: this.categoria.trim() } : {}),
      precio_compra: precioC,
      precio_venta: precioV,
      stock: this.stock,
      ...(this.unidad.trim() ? { unidad_medida: this.unidad.trim() } : {}),
      ...(this.imagen.trim() ? { imagen_url: this.imagen.trim() } : {}),
    };
    this.guardando.set(true);
    const modo = this.modal();
    try {
      if (modo === 'nueva') {
        await this.service.crear(datos);
      } else if (typeof modo === 'number') {
        // PATCH sin id_veterinaria: no se puede mover de clinica
        const { id_veterinaria: _vet, ...cambios } = datos;
        await this.service.editar(modo, cambios);
      }
      this.cerrarModal();
      await this.cargar();
    } catch (err) {
      this.errorModal.set(mensajeDeError(err, 'No se pudo guardar el producto'));
    } finally {
      this.guardando.set(false);
    }
  }

  async desactivar(p: Producto): Promise<void> {
    if (!confirm(`¿Desactivar ${p.nombre_producto}? El catálogo ya no lo mostrará.`)) return;
    try {
      await this.service.desactivar(p.id_producto);
      await this.cargar();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo desactivar'));
    }
  }

  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }
}
