import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminProductosService } from './productos.service';

describe('AdminProductosService', () => {
  let service: AdminProductosService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminProductosService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /productos', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/productos');
    req.flush([{ id_producto: 3, stock: 7 }]);
    expect((await promesa)[0].stock).toBe(7);
  });

  it('crear() hace POST /productos con el payload', async () => {
    const datos = {
      id_veterinaria: 1, nombre_producto: 'Alimento', precio_compra: '10.00',
      precio_venta: '18.50', stock: 7,
    };
    const promesa = service.crear(datos);
    const req = http.expectOne('/productos');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush({ id_producto: 8, ...datos });
    expect((await promesa).id_producto).toBe(8);
  });

  it('editar() hace PATCH /productos/{id} (subir stock via PATCH)', async () => {
    const promesa = service.editar(8, { stock: 20 });
    const req = http.expectOne('/productos/8');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ stock: 20 });
    req.flush({ id_producto: 8, stock: 20 });
    expect((await promesa).stock).toBe(20);
  });

  it('desactivar() hace DELETE /productos/{id} (baja logica)', async () => {
    const promesa = service.desactivar(8);
    const req = http.expectOne('/productos/8');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_producto: 8, activo: false });
    expect((await promesa).activo).toBe(false);
  });

  it('veterinarias() pide GET /veterinarias', async () => {
    const promesa = service.veterinarias();
    const req = http.expectOne('/veterinarias');
    req.flush([{ id_veterinaria: 1, nombre_comercial: 'Central' }]);
    expect((await promesa)[0].id_veterinaria).toBe(1);
  });
});
