import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TiendaService } from './tienda.service';
import { Producto } from './tienda.models';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';

const ICONO_CATEGORIA: Record<string, string> = {
  alimento: '🦴',
  juguete: '🧸',
  medicacion: '💊',
  accesorio: '🐕‍🦺',
  accesorios: '🐕‍🦺',
  higiene: '🧼',
};

/** gradiente del fondo de la imagen, por categoria (clases completas:
 * Tailwind las necesita literal en el codigo para generarlas). */
const GRADIENTE_CATEGORIA: Record<string, string> = {
  alimento: 'from-amber-100 to-orange-50',
  juguete: 'from-sky-100 to-blue-50',
  medicacion: 'from-rose-100 to-pink-50',
  accesorio: 'from-emerald-100 to-teal-50',
  accesorios: 'from-emerald-100 to-teal-50',
  higiene: 'from-violet-100 to-fuchsia-50',
};

@Component({
  selector: 'app-tienda',
  imports: [RouterLink, FormsModule],
  templateUrl: './tienda.html',
  styleUrl: './tienda.css',
})
export class Tienda implements OnInit {
  private tiendaService = inject(TiendaService);
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  productos = signal<Producto[]>([]);

  /** cantidades elegidas por producto (default 1). */
  cantidades = signal<Record<number, number>>({});
  /** avisos temporales por producto-id: '✔ agregado' o el error del backend. */
  avisos = signal<Record<number, string>>({});
  agregando = signal<number | null>(null);
  cantidadEnCarrito = computed(() => this.tiendaService.cantidadCarrito?.() ?? 0);

  busqueda = signal('');
  filtroCategoria = signal('');
  filtroVeterinaria = signal<number | null>(null);

  categorias = computed(() =>
    [...new Set(this.productos().map((p) => p.categoria ?? 'otros'))].sort(),
  );
  veterinariasDisponibles = computed(() =>
    [...new Set(this.productos().map((p) => p.id_veterinaria))].sort((a, b) => a - b),
  );

  visibles = computed(() => {
    const q = this.busqueda().trim().toLowerCase();
    const cat = this.filtroCategoria();
    const vet = this.filtroVeterinaria();
    return this.productos().filter((p) => {
      if (cat && (p.categoria ?? 'otros') !== cat) return false;
      if (vet !== null && p.id_veterinaria !== vet) return false;
      if (!q) return true;
      return (
        p.nombre_producto.toLowerCase().includes(q) ||
        (p.descripcion ?? '').toLowerCase().includes(q)
      );
    });
  });

  ngOnInit(): void {
    void this.cargar();
    void this.refrescarCarrito();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar();
      this.productos.set(await this.tiendaService.productos());
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar el catálogo'));
    } finally {
      this.cargando.set(false);
    }
  }

  async refrescarCarrito(): Promise<void> {
    try {
      if (typeof this.tiendaService.refrescarCantidad === 'function') {
        await this.tiendaService.refrescarCantidad();
      }
    } catch {
      // badge silencioso del carrito
    }
  }

  /** helper para el template: Number() no existe en el contexto de template. */
  num(v: unknown): number {
    return Number(v);
  }

  qty(id: number): number {
    return this.cantidades()[id] ?? 1;
  }

  setQty(id: number, valor: number): void {
    this.cantidades.update((c) => ({ ...c, [id]: valor }));
  }

  async agregar(p: Producto): Promise<void> {
    if (this.agregando() !== null) return;
    const cantidad = this.qty(p.id_producto);
    this.agregando.set(p.id_producto);
    try {
      const activo = await this.tiendaService.carritoActivo();
      await this.tiendaService.agregar(activo.id_carrito, p.id_producto, cantidad);
      this.mostrarAvisoTemporal(p.id_producto, `✔ ${cantidad} agregado${cantidad > 1 ? 's' : ''} al carrito`);
      await this.refrescarCarrito();
    } catch (err) {
      this.mostrarAvisoTemporal(p.id_producto, mensajeDeError(err, 'No se pudo agregar'));
    } finally {
      this.agregando.set(null);
    }
  }

  private mostrarAvisoTemporal(id: number, texto: string): void {
    this.avisos.update((a) => ({ ...a, [id]: texto }));
    setTimeout(() => {
      this.avisos.update((a) => {
        const copia = { ...a };
        delete copia[id];
        return copia;
      });
    }, 2500);
  }

  icono(p: Producto): string {
    if (p.imagen_url) return '';
    return ICONO_CATEGORIA[(p.categoria ?? '').toLowerCase()] ?? '📦';
  }

  /** gradiente de la zona de imagen por categoria. */
  gradiente(p: Producto): string {
    return GRADIENTE_CATEGORIA[(p.categoria ?? '').toLowerCase()] ?? 'from-slate-100 to-slate-50';
  }

  /** chip de stock con semantica: sin stock rojo, pocas unidades ambar. */
  badgeStock(p: Producto): { texto: string; clase: string } {
    if (p.stock <= 0) return { texto: 'Sin stock', clase: 'bg-rose-100 text-rose-700' };
    if (p.stock <= 5) return { texto: `¡Últimas ${p.stock}!`, clase: 'bg-amber-100 text-amber-700' };
    return { texto: 'Disponible', clase: 'bg-emerald-100 text-emerald-700' };
  }

  precio(p: Producto): string {
    return `$ ${Number(p.precio_venta).toFixed(2)}`;
  }
}
