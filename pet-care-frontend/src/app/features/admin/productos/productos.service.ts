import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Producto (ProductoResponse). Decimal llega como string. */
export interface ProductoAdmin {
  id_producto: number;
  id_veterinaria: number;
  nombre_producto: string;
  descripcion?: string | null;
  categoria?: string | null;
  precio_compra: string | number;
  precio_venta: string | number;
  stock: number;
  unidad_medida?: string | null;
  imagen_url?: string | null;
  activo?: boolean;
}

/** Payload de ProductoCreate / ProductoUpdate. */
export interface ProductoDatos {
  id_veterinaria: number;
  nombre_producto: string;
  descripcion?: string;
  categoria?: string;
  precio_compra: string | number;
  precio_venta: string | number;
  stock: number;
  unidad_medida?: string;
  imagen_url?: string;
}

/** Gestion de productos (solo admin). Contrato: app/routers/productos.py.
 *  GET lista solo activos; desactivados no son reactivables via PATCH. */
@Injectable({ providedIn: 'root' })
export class AdminProductosService {
  private http = inject(HttpClient);

  /** GET /productos: activos de todas las veterinarias. */
  listar(): Promise<ProductoAdmin[]> {
    return firstValueFrom(this.http.get<ProductoAdmin[]>('/productos'));
  }

  crear(datos: ProductoDatos): Promise<ProductoAdmin> {
    return firstValueFrom(this.http.post<ProductoAdmin>('/productos', datos));
  }

  editar(id: number, cambios: Partial<ProductoDatos>): Promise<ProductoAdmin> {
    return firstValueFrom(this.http.patch<ProductoAdmin>(`/productos/${id}`, cambios));
  }

  desactivar(id: number): Promise<ProductoAdmin> {
    return firstValueFrom(this.http.delete<ProductoAdmin>(`/productos/${id}`));
  }

  /** GET /veterinarias para el select del form. */
  veterinarias(): Promise<{ id_veterinaria: number; nombre_comercial: string }[]> {
    return firstValueFrom(this.http.get<{ id_veterinaria: number; nombre_comercial: string }[]>('/veterinarias'));
  }
}
