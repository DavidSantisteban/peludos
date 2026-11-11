import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AdminProductosService, ProductoAdmin, ProductoDatos } from './productos.service';
import { mensajeDeError } from '../../../core/api-error';

@Component({
  selector: 'app-admin-productos',
  imports: [RouterLink, FormsModule],
  templateUrl: './productos.html',
  styleUrl: './productos.css',
})
export class AdminProductos implements OnInit {
  private service = inject(AdminProductosService);

  cargando = signal(true);
  error = signal<string | null>(null);
  lista = signal<ProductoAdmin[]>([]);
  veterinarias = signal<{ id_veterinaria: number; nombre_comercial: string }[]>([]);

  filtroVet = signal(0); // 0 = todas
  visibles = computed(() =>
    this.filtroVet() === 0
      ? this.lista()
      : this.lista().filter((p) => p.id_veterinaria === this.filtroVet()),
  );

  modal = signal<'nueva' | number | null>(null);
  guardando = signal(false);
  errorModal = signal<string | null>(null);

  idVeterinaria = 1;
  nombre = '';
  descripcion = '';
  categoria = '';
  precioCompra = '';
  precioVenta = '';
  stock = 1;
  unidad = '';
  imagen = '';

  nombreVet(id: number): string {
    return this.veterinarias().find((v) => v.id_veterinaria === id)?.nombre_comercial ?? `Vet #${id}`;
  }

  ngOnInit(): void {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const [productos, vets] = await Promise.all([this.service.listar(), this.service.veterinarias()]);
      this.lista.set(productos);
      this.veterinarias.set(vets);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudieron cargar los productos'));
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

  abrirEdicion(p: ProductoAdmin): void {
    this.modal.set(p.id_producto);
    this.errorModal.set(null);
    this.idVeterinaria = p.id_veterinaria;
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
    const datos: ProductoDatos = {
      id_veterinaria: this.idVeterinaria,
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
        await this.service.editar(modo, datos);
      }
      this.cerrarModal();
      await this.cargar();
    } catch (err) {
      this.errorModal.set(mensajeDeError(err, 'No se pudo guardar el producto'));
    } finally {
      this.guardando.set(false);
    }
  }

  async desactivar(p: ProductoAdmin): Promise<void> {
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

  /** helper para el template: Number() no existe en el contexto de template. */
  num(v: unknown): number {
    return Number(v);
  }
}
