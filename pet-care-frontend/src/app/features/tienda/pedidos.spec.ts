import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { Pedidos } from './pedidos';
import { TiendaService } from './tienda.service';
import { ResenasService } from '../resenas/resenas.service';
import { ReferenciasService } from '../../core/referencias.service';
import { Pedido } from './tienda.models';

function pedido(estado: string, id: number): Pedido {
  return {
    id_pedido: id,
    id_usuario: 1,
    id_veterinaria: 1,
    id_carrito: 1,
    fecha_pedido: '2026-11-10T10:00:00',
    total: '32.50',
    estado_pedido: estado,
    metodo_pago: 'efectivo',
    direccion_entrega: 'Av. Demo 1234',
    notas: null,
    fecha_entrega: null,
  };
}

describe('Pedidos del cliente - cancelacion y confirmacion de recepcion', () => {
  let caja: ComponentFixture<Pedidos>;
  let tienda: {
    pedidos: ReturnType<typeof vi.fn>;
    cambiarEstadoPedido: ReturnType<typeof vi.fn>;
  };

  function preparar(pedidosIniciales: Pedido[]): void {
    tienda = {
      pedidos: vi.fn().mockResolvedValue(pedidosIniciales),
      cambiarEstadoPedido: vi.fn(),
    };
    TestBed.configureTestingModule({
      imports: [Pedidos],
      providers: [
        provideRouter([]),
        { provide: TiendaService, useValue: tienda },
        {
          provide: ResenasService,
          useValue: { crear: () => Promise.resolve({}) },
        },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: (id: number) => `Veterinaria ${id}`,
          },
        },
      ],
    });
    caja = TestBed.createComponent(Pedidos);
  }

  function botones(): string[] {
    return Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).map(
      (b) => b.textContent?.trim() ?? '',
    );
  }

  /** el listado carga en ngOnInit con promesas: espera el microtask y repinta. */
  async function cargado(): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  it('un pedido pendiente muestra Cancelar pedido y no Confirmar recepcion', async () => {
    preparar([pedido('pendiente', 1)]);
    await cargado();
    expect(botones().some((t) => t.includes('Cancelar pedido'))).toBe(true);
    expect(botones().some((t) => t.includes('Confirmar recepción'))).toBe(false);
  });

  it('un pedido enviado muestra Confirmar recepcion y no Cancelar pedido', async () => {
    preparar([pedido('enviado', 2)]);
    await cargado();
    expect(botones().some((t) => t.includes('Confirmar recepción'))).toBe(true);
    expect(botones().some((t) => t.includes('Cancelar pedido'))).toBe(false);
  });

  it('un pedido en preparacion (procesando) no ofrece ninguna de las dos acciones', async () => {
    preparar([pedido('procesando', 3)]);
    await cargado();
    expect(botones().some((t) => t.includes('Cancelar pedido'))).toBe(false);
    expect(botones().some((t) => t.includes('Confirmar recepción'))).toBe(false);
  });

  it('cancelar() pide el estado cancelado al servicio y avisa', async () => {
    const inicial = pedido('pendiente', 4);
    preparar([inicial]);
    await cargado();
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    tienda.cambiarEstadoPedido.mockResolvedValue(pedido('cancelado', 4));

    await caja.componentInstance.cancelar(inicial);
    caja.detectChanges();

    expect(tienda.cambiarEstadoPedido).toHaveBeenCalledWith(4, 'cancelado');
    expect(caja.componentInstance.avisos()[4]).toContain('cancelado');
  });

  it('confirmarRecepcion() pide el estado entregado al servicio y avisa', async () => {
    const inicial = pedido('enviado', 5);
    preparar([inicial]);
    await cargado();
    tienda.cambiarEstadoPedido.mockResolvedValue(pedido('entregado', 5));

    await caja.componentInstance.confirmarRecepcion(inicial);
    caja.detectChanges();

    expect(tienda.cambiarEstadoPedido).toHaveBeenCalledWith(5, 'entregado');
    expect(caja.componentInstance.avisos()[5]).toContain('Recepción confirmada');
  });

  it('ver que pedi: despliega las lineas del detalle', async () => {
    const conDetalle = pedido('entregado', 6);
    conDetalle.items = [
      { id_producto: 1, nombre_producto: 'Alimento premium', cantidad: 2, precio_unitario: '15.90', subtotal: '31.80' },
    ];
    preparar([conDetalle]);
    await cargado();

    let texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Ver qué pedí');
    expect(texto).not.toContain('Alimento premium');

    caja.componentInstance.toggleDetalle(6);
    caja.detectChanges();
    texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Alimento premium × 2');
    expect(texto).toContain('31.80');
    expect(texto).toContain('Ocultar detalle');
  });
});
