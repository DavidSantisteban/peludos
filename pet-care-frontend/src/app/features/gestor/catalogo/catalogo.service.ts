import { Injectable, inject } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { firstValueFrom } from 'rxjs';

/** Producto (ProductoResponse). Decimal llega como string. */
export interface Producto {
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

/** Payload de ProductoCreate/ProductoUpdate. El id_veterinaria lo fija la
 * pagina con la veterinaria del gestor: mover a otra clinica da 400. */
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

/** Catalogo de la clinica. Contratos: app/routers/productos.py (F3):
 * solo el gestor publica/edita en su veterinaria; otro gestor recibe
 * 400 (create/mover) o 404 (patch/delete ajeno). GET es publico,
 * la pagina filtra por su veterinaria. */
@Injectable({ providedIn: 'root' })
export class CatalogoService {
  private http = inject(HttpClient);

  listar(): Promise<Producto[]> {
    return firstValueFrom(this.http.get<Producto[]>('/productos/mi-veterinaria'));
  }

  crear(datos: ProductoDatos): Promise<Producto> {
    return firstValueFrom(this.http.post<Producto>('/productos', datos));
  }

  editar(id: number, cambios: Partial<ProductoDatos>): Promise<Producto> {
    return firstValueFrom(this.http.patch<Producto>(`/productos/${id}`, cambios));
  }

  desactivar(id: number): Promise<Producto> {
    return firstValueFrom(this.http.delete<Producto>(`/productos/${id}`));
  }
}
