import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Tienda } from './tienda';
import { TiendaService } from './tienda.service';
import { Producto } from './tienda.models';
import { ReferenciasService } from '../../core/referencias.service';

function producto(over: Partial<Producto> = {}): Producto {
  return {
    id_producto: 1,
    id_veterinaria: 1,
    nombre_producto: 'Alimento premium',
    descripcion: 'Carne como primer ingrediente',
    categoria: 'alimento',
    precio_venta: '32.50',
    stock: 12,
    unidad_medida: 'kg',
    imagen_url: null,
    ...over,
  };
}

describe('Tienda - tarjetas de producto', () => {
  let caja: ComponentFixture<Tienda>;
  let llamadas: string[];

  function montar(productos: Producto[]): ComponentFixture<Tienda> {
    llamadas = [];
    TestBed.configureTestingModule({
      imports: [Tienda],
      providers: [
        provideRouter([]),
        {
          provide: TiendaService,
          useValue: {
            productos: () => Promise.resolve(productos),
            carritoActivo: () => Promise.resolve({ id_carrito: 1 }),
            detallesDe: () => Promise.resolve([]),
            refrescarCantidad: () => Promise.resolve(),
            cantidadCarrito: () => 0,
            agregar: (idCarrito: number, idProducto: number, cantidad: number) => {
              llamadas.push(`carrito ${idCarrito} · producto ${idProducto} x${cantidad}`);
              return Promise.resolve({});
            },
          },
        },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: (id: number) => `Vet ${id}`,
          },
        },
      ],
    });
    caja = TestBed.createComponent(Tienda);
    return caja;
  }

  async function cargado(): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  it('sin stock deshabilita el boton y marca el chip rojo', async () => {
    montar([producto({ stock: 0, nombre_producto: 'Collar agotado' })]);
    await cargado();

    const html = caja.nativeElement as HTMLElement;
    const boton = Array.from(html.querySelectorAll('button')).find((b) => b.textContent?.includes('Agregar')) as HTMLButtonElement;
    expect(boton).toBeTruthy();
    expect(boton.disabled).toBe(true);
    expect(html.textContent).toContain('Sin stock');
  });

  it('pocas unidades muestran ¡Ultimas N! en ambar; el resto Disponible', async () => {
    montar([producto({ stock: 3, nombre_producto: 'Pocas' }), producto({ stock: 40, nombre_producto: 'Suficiente' })]);
    await cargado();

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('¡Últimas 3!');
    expect(texto).toContain('Disponible');
  });

  it('la categoria accesorios usa su icono vectorial collar', async () => {
    montar([producto({ categoria: 'accesorios', descripcion: null })]);
    await cargado();

    const slot = (caja.nativeElement as HTMLElement).querySelector('[data-icon="collar"]');
    expect(slot).toBeTruthy();
  });

  it('con imagen_url usa la foto del producto en la tarjeta', async () => {
    montar([producto({ imagen_url: 'https://ejemplo.com/foto.jpg' })]);
    await cargado();

    const img = (caja.nativeElement as HTMLElement).querySelector('img');
    expect(img?.getAttribute('src')).toBe('https://ejemplo.com/foto.jpg');
  });

  it('agregar en 1 clic manda la cantidad elegida al carrito activo y avisa', async () => {
    montar([producto()]);
    await cargado();

    caja.componentInstance.setQty(1, 2);
    await caja.componentInstance.agregar(producto());
    caja.detectChanges();

    expect(llamadas).toEqual(['carrito 1 · producto 1 x2']);
    expect((caja.nativeElement as HTMLElement).textContent).toContain('agregados al carrito');
  });

  it('buscar por texto y filtrar por veterinaria actualiza visibles reactivamente', async () => {
    montar([
      producto({ id_producto: 1, id_veterinaria: 1, nombre_producto: 'Alimento Perro' }),
      producto({ id_producto: 2, id_veterinaria: 2, nombre_producto: 'Collar Gato' }),
    ]);
    await cargado();

    caja.componentInstance.busqueda.set('collar');
    expect(caja.componentInstance.visibles().map((p) => p.id_producto)).toEqual([2]);

    caja.componentInstance.busqueda.set('');
    caja.componentInstance.filtroVeterinaria.set(1);
    expect(caja.componentInstance.visibles().map((p) => p.id_producto)).toEqual([1]);
  });
});
