import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { PedidosVeterinaria } from './pedidos';
import { PedidosVeterinariaService } from './pedidos-veterinaria.service';
import { Pedido } from '../../tienda/tienda.models';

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

describe('Pedidos de la veterinaria - el profesional despacha hasta enviado', () => {
  let caja: ComponentFixture<PedidosVeterinaria>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [PedidosVeterinaria],
      providers: [
        provideRouter([]),
        {
          provide: PedidosVeterinariaService,
          useValue: { listar: () => Promise.resolve([]), cambiarEstado: () => Promise.resolve({}) },
        },
      ],
    }).compileComponents();
    caja = TestBed.createComponent(PedidosVeterinaria);
  });

  it('un pedido enviado no ofrece avanzar a entregado: lo cierra el cliente', async () => {
    // el listado carga en ngOnInit: primero deja terminar cargar() (queda
    // con el stub vacio) y despues siembro el pedido enviado.
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.componentInstance.lista.set([pedido('enviado', 1)]);
    caja.detectChanges();

    expect(caja.componentInstance.siguiente('enviado')).toBeNull();
    expect(caja.componentInstance.botonSiguiente('enviado')).toBeNull();
    // y en su lugar muestra la espera de la confirmacion del cliente
    const html = caja.nativeElement as HTMLElement;
    expect(html.textContent).toContain('Esperando confirmación del cliente');
  });

  it('el ciclo de despacho sigue completo hasta enviado', () => {
    expect(caja.componentInstance.siguiente('pendiente')).toBe('confirmado');
    expect(caja.componentInstance.siguiente('confirmado')).toBe('procesando');
    expect(caja.componentInstance.siguiente('procesando')).toBe('enviado');
    expect(caja.componentInstance.puedeCancelar('pendiente')).toBe(true);
    expect(caja.componentInstance.puedeCancelar('confirmado')).toBe(true);
    expect(caja.componentInstance.puedeCancelar('procesando')).toBe(false);
  });
});
