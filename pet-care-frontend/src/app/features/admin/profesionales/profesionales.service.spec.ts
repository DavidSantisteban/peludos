import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminProfesionalesService } from './profesionales.service';

describe('AdminProfesionalesService', () => {
  let service: AdminProfesionalesService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminProfesionalesService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /profesionales', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/profesionales');
    req.flush([{ id_profesional: 1 }]);
    expect((await promesa)[0].id_profesional).toBe(1);
  });

  it('crear() hace POST /profesionales con la ficha', async () => {
    const datos = {
      id_veterinaria: 1, nombre_completo: 'Ana Veterinaria',
      especialidad: 'Clinica', numero_registro_profesional: 'REG-001',
    };
    const promesa = service.crear(datos);
    const req = http.expectOne('/profesionales');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush({ id_profesional: 2, ...datos });
    expect((await promesa).id_profesional).toBe(2);
  });

  it('editar() hace PATCH /profesionales/{id}', async () => {
    const promesa = service.editar(2, { telefono: '+5981111' });
    const req = http.expectOne('/profesionales/2');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ telefono: '+5981111' });
    req.flush({ id_profesional: 2 });
    await promesa;
  });

  it('desactivar() hace DELETE /profesionales/{id} (baja logica)', async () => {
    const promesa = service.desactivar(2);
    const req = http.expectOne('/profesionales/2');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_profesional: 2, activo: false });
    expect((await promesa).activo).toBe(false);
  });

  it('crearCuenta() hace POST /profesionales/{id}/cuenta con correo y contrasena', async () => {
    const promesa = service.crearCuenta(2, 'ana.v2@peludos.com', 'VetPass123');
    const req = http.expectOne('/profesionales/2/cuenta');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ correo_electronico: 'ana.v2@peludos.com', contrasena: 'VetPass123' });
    req.flush({ id_profesional: 2, id_usuario: 12 });
    expect((await promesa).id_usuario).toBe(12);
  });

  it('veterinarias() pide GET /veterinarias', async () => {
    const promesa = service.veterinarias();
    const req = http.expectOne('/veterinarias');
    req.flush([{ id_veterinaria: 1, nombre_comercial: 'Central' }]);
    expect((await promesa)[0].nombre_comercial).toBe('Central');
  });
});
