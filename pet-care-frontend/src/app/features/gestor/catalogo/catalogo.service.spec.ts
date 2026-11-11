import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { CatalogoService } from './catalogo.service';

describe('CatalogoService', () => {
  let service: CatalogoService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(CatalogoService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /productos (la pagina filtra por su veterinaria)', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/productos');
    req.flush([]);
    expect(await promesa).toEqual([]);
  });

  it('crear() hace POST /productos con la veterinaria de la ficha', async () => {
    const promesa = service.crear({
      id_veterinaria: 2,
      nombre_producto: 'Alimento premium',
      precio_compra: '10.00',
      precio_venta: '15.90',
      stock: 8,
    });
    const req = http.expectOne('/productos');
    expect(req.request.method).toBe('POST');
    expect(req.request.body.id_veterinaria).toBe(2);
    req.flush({ id_producto: 4, ...req.request.body, activo: true });
    expect((await promesa).id_producto).toBe(4);
  });

  it('editar() hace PATCH /productos/{id} sin cambiar de veterinaria', async () => {
    const promesa = service.editar(4, { stock: 3 });
    const req = http.expectOne('/productos/4');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ stock: 3 });
    req.flush({ id_producto: 4, stock: 3 });
    expect((await promesa).stock).toBe(3);
  });

  it('desactivar() hace DELETE /productos/{id}', async () => {
    const promesa = service.desactivar(4);
    const req = http.expectOne('/productos/4');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_producto: 4, activo: false });
    expect((await promesa).activo).toBe(false);
  });
});
