import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminVeterinariasService } from './veterinarias.service';

describe('AdminVeterinariasService', () => {
  let service: AdminVeterinariasService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminVeterinariasService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /veterinarias', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/veterinarias');
    req.flush([{ id_veterinaria: 1, nombre_comercial: 'Central' }]);
    expect((await promesa)[0].nombre_comercial).toBe('Central');
  });

  it('crear() hace POST /veterinarias con los datos', async () => {
    const datos = { nombre_comercial: 'Nueva', direccion: 'Calle 1', telefono: '+598000' };
    const promesa = service.crear(datos);
    const req = http.expectOne('/veterinarias');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush({ id_veterinaria: 2, ...datos });
    expect((await promesa).id_veterinaria).toBe(2);
  });

  it('editar() hace PATCH /veterinarias/{id} con solo los campos cambiados', async () => {
    const promesa = service.editar(1, { horario_atencion: '9-17' });
    const req = http.expectOne('/veterinarias/1');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ horario_atencion: '9-17' });
    req.flush({ id_veterinaria: 1 });
    await promesa;
  });

  it('desactivar() hace DELETE /veterinarias/{id} (baja logica)', async () => {
    const promesa = service.desactivar(1);
    const req = http.expectOne('/veterinarias/1');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_veterinaria: 1, activo: false });
    expect((await promesa).activo).toBe(false);
  });
});
