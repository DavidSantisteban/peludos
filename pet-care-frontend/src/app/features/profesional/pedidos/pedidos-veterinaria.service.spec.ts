import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { PedidosVeterinariaService } from './pedidos-veterinaria.service';

describe('PedidosVeterinariaService', () => {
  let service: PedidosVeterinariaService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PedidosVeterinariaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /pedidos/mi-veterinaria', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/pedidos/mi-veterinaria');
    req.flush([{ id_pedido: 7, estado_pedido: 'pendiente' }]);
    expect((await promesa)[0].id_pedido).toBe(7);
  });

  it('cambiarEstado() hace PATCH /pedidos/{id}/estado', async () => {
    const promesa = service.cambiarEstado(7, 'confirmado');
    const req = http.expectOne('/pedidos/7/estado');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ estado_pedido: 'confirmado' });
    req.flush({ id_pedido: 7, estado_pedido: 'confirmado' });
    expect((await promesa).estado_pedido).toBe('confirmado');
  });
});
