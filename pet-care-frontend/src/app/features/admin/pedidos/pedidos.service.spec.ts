import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminPedidosService } from './pedidos.service';

describe('AdminPedidosService', () => {
  let service: AdminPedidosService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminPedidosService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /pedidos/todos (supervision global)', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/pedidos/todos');
    req.flush([{ id_pedido: 3 }, { id_pedido: 7 }]);
    expect((await promesa).length).toBe(2);
  });
});
