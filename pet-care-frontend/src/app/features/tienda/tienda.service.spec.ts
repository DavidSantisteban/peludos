import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TiendaService } from './tienda.service';

describe('TiendaService', () => {
  let service: TiendaService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(TiendaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('productos() pide GET /productos', async () => {
    const promesa = service.productos();
    const req = http.expectOne('/productos');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_producto: 3, nombre_producto: 'Alimento', precio_venta: '18.50', stock: 7 }]);
    expect((await promesa)[0].precio_venta).toBe('18.50');
  });

  it('carritoActivo() hace POST /carritos con body vacio (idempotente en el backend)', async () => {
    const promesa = service.carritoActivo();
    const req = http.expectOne('/carritos');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({});
    req.flush({ id_carrito: 5, estado: 'activo' });
    expect((await promesa).id_carrito).toBe(5);
  });

  it('agregar() hace POST /carritos/{id}/detalles con id_producto y cantidad', async () => {
    const promesa = service.agregar(5, 3, 2);
    const req = http.expectOne('/carritos/5/detalles');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ id_producto: 3, cantidad: 2 });
    req.flush({ id_detalle_carrito: 9, id_producto: 3, cantidad: 2, subtotal: '37.00' });
    expect((await promesa).id_detalle_carrito).toBe(9);
  });

  it('cambiarCantidad() hace PATCH /carritos/{id}/detalles/{idDetalle}', async () => {
    const promesa = service.cambiarCantidad(5, 9, 5);
    const req = http.expectOne('/carritos/5/detalles/9');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ cantidad: 5 });
    req.flush({ id_detalle_carrito: 9, cantidad: 5 });
    expect((await promesa).cantidad).toBe(5);
  });

  it('quitar() hace DELETE /carritos/{id}/detalles/{idDetalle}', async () => {
    const promesa = service.quitar(5, 9);
    const req = http.expectOne('/carritos/5/detalles/9');
    expect(req.request.method).toBe('DELETE');
    req.flush(null);
    await promesa;
  });

  it('abandonar() hace PATCH /carritos/{id} con estado abandonado', async () => {
    const promesa = service.abandonar(5);
    const req = http.expectOne('/carritos/5');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ estado: 'abandonado' });
    req.flush({ id_carrito: 5, estado: 'abandonado' });
    expect((await promesa).estado).toBe('abandonado');
  });

  it('checkout() hace POST /pedidos con el payload completo', async () => {
    const promesa = service.checkout(5, 1, 'Calle Falsa 123', 'efectivo', 'tocar timbre');
    const req = http.expectOne('/pedidos');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      id_carrito: 5,
      id_veterinaria: 1,
      direccion_entrega: 'Calle Falsa 123',
      metodo_pago: 'efectivo',
      notas: 'tocar timbre',
    });
    req.flush({ id_pedido: 1, total: '92.50', estado_pedido: 'pendiente' });
    expect((await promesa).total).toBe('92.50');
  });

  it('checkout() omite metodo_pago y notas cuando vienen vacios', async () => {
    const promesa = service.checkout(5, 1, 'Calle Falsa 123');
    const req = http.expectOne('/pedidos');
    expect(req.request.body).toEqual({
      id_carrito: 5,
      id_veterinaria: 1,
      direccion_entrega: 'Calle Falsa 123',
    });
    req.flush({ id_pedido: 2 });
    await promesa;
  });

  it('pedidos() pide GET /pedidos', async () => {
    const promesa = service.pedidos();
    const req = http.expectOne('/pedidos');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_pedido: 1, estado_pedido: 'pendiente' }]);
    expect((await promesa)[0].estado_pedido).toBe('pendiente');
  });

  it('cambiarEstadoPedido() hace PATCH /pedidos/{id}/estado con estado_pedido', async () => {
    const promesa = service.cambiarEstadoPedido(7, 'entregado');
    const req = http.expectOne('/pedidos/7/estado');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ estado_pedido: 'entregado' });
    req.flush({ id_pedido: 7, estado_pedido: 'entregado' });
    expect((await promesa).estado_pedido).toBe('entregado');
  });
});
