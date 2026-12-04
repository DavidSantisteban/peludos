import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { TiendaService } from './tienda.service';
import { Carrito as ICarrito, DetalleCarrito, Producto } from './tienda.models';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';
import { AppIcon } from '../../shared/icon/icon';
import { PetIllustration } from '../../shared/pet-illustration/pet-illustration';

@Component({
  selector: 'app-carrito',
  imports: [RouterLink, FormsModule, AppIcon, PetIllustration],
  templateUrl: './carrito.html',
  styleUrl: './carrito.css',
})
export class CarritoPage implements OnInit {
  private tiendaService = inject(TiendaService);
  private router = inject(Router);
  refs = inject(ReferenciasService);

  cargando = signal(true);
  error = signal<string | null>(null);
  carrito = signal<ICarrito | null>(null);
  lineas = signal<{ detalle: DetalleCarrito; producto: Producto | undefined }[]>([]);

  enviando = signal(false);
  errorForm = signal<string | null>(null);

  direccion = '';
  metodoPago = '';
  notas = '';

  /** ids de veterinaria presentes en el carrito. */
  vetsEnCarrito = computed(() => {
    const set = new Set<number>();
    for (const { producto } of this.lineas()) {
      if (producto) set.add(producto.id_veterinaria);
    }
    return [...set];
  });
  /** checkout solo con productos de una sola veterinaria (regla del backend). */
  mezclaVets = computed(() => this.vetsEnCarrito().length > 1);
  vetUnica = computed(() => (this.vetsEnCarrito().length === 1 ? this.vetsEnCarrito()[0] : null));
  total = computed(() => this.lineas().reduce((acc, l) => acc + Number(l.detalle.subtotal), 0));

  /** helper para el template: Number() no existe en el contexto de template. */
  dinero(v: string | number): string {
    return Number(v).toFixed(2);
  }

  async ngOnInit(): Promise<void> {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const activo = await this.tiendaService.carritoActivo();
      this.carrito.set(activo);
      await this.cargarDetalles();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar tu carrito'));
    } finally {
      this.cargando.set(false);
    }
  }

  private async cargarDetalles(): Promise<void> {
    const car = this.carrito();
    if (!car) return;
    void this.refs.asegurar();
    const [detalles, productos] = await Promise.all([
      this.tiendaService.detallesDe(car.id_carrito),
      this.tiendaService.productos(),
    ]);
    const porId = new Map(productos.map((p) => [p.id_producto, p]));
    this.lineas.set(detalles.map((d) => ({ detalle: d, producto: porId.get(d.id_producto) })));
    this.tiendaService.cantidadCarrito.set(detalles.reduce((acc, d) => acc + d.cantidad, 0));
  }

  async cambiarCantidad(linea: { detalle: DetalleCarrito }, nueva: number): Promise<void> {
    const car = this.carrito();
    if (!car || nueva < 1) return;
    try {
      await this.tiendaService.cambiarCantidad(car.id_carrito, linea.detalle.id_detalle_carrito, nueva);
      await this.cargarDetalles();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo cambiar la cantidad'));
    }
  }

  async quitar(linea: { detalle: DetalleCarrito }): Promise<void> {
    const car = this.carrito();
    if (!car) return;
    try {
      await this.tiendaService.quitar(car.id_carrito, linea.detalle.id_detalle_carrito);
      await this.cargarDetalles();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo quitar el producto'));
    }
  }

  async abandonar(): Promise<void> {
    const car = this.carrito();
    if (!car || !confirm('¿Vaciar tu carrito? Deja de estar activo y se crea uno nuevo la próxima vez que agregues.')) return;
    try {
      await this.tiendaService.abandonar(car.id_carrito);
      await this.cargar();
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo vaciar el carrito'));
    }
  }

  async checkout(): Promise<void> {
    if (!this.vetUnica()) return;
    if (!this.direccion.trim()) {
      this.errorForm.set('La dirección de entrega es obligatoria');
      return;
    }
    this.enviando.set(true);
    this.errorForm.set(null);
    try {
      await this.tiendaService.checkout(
        this.carrito()!.id_carrito,
        this.vetUnica()!,
        this.direccion.trim(),
        this.metodoPago.trim() || undefined,
        this.notas.trim() || undefined,
      );
      // el carrito quedó 'comprado'; pedimos el activo nuevo (queda vacío)
      await this.tiendaService.carritoActivo();
      this.tiendaService.cantidadCarrito.set(0);
      void this.router.navigate(['/pedidos']);
    } catch (err) {
      this.errorForm.set(mensajeDeError(err, 'No se pudo completar la compra'));
    } finally {
      this.enviando.set(false);
    }
  }
}
