import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { PersonalService } from './personal.service';

describe('PersonalService', () => {
  let service: PersonalService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(PersonalService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /profesionales (la pagina filtra por su veterinaria)', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/profesionales');
    req.flush([]);
    expect(await promesa).toEqual([]);
  });

  it('crear() hace POST /profesionales con la veterinaria de la ficha', async () => {
    const promesa = service.crear({
      id_veterinaria: 2,
      nombre_completo: 'Ana Vet',
      especialidad: 'medicina general',
      numero_registro_profesional: 'REG-900',
    });
    const req = http.expectOne('/profesionales');
    expect(req.request.method).toBe('POST');
    expect(req.request.body.id_veterinaria).toBe(2);
    req.flush({ id_profesional: 1, ...req.request.body, activo: true });
    expect((await promesa).id_profesional).toBe(1);
  });

  it('editar() hace PATCH /profesionales/{id}', async () => {
    const promesa = service.editar(3, { especialidad: 'cirugia' });
    const req = http.expectOne('/profesionales/3');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ especialidad: 'cirugia' });
    req.flush({ id_profesional: 3, especialidad: 'cirugia' });
    expect((await promesa).especialidad).toBe('cirugia');
  });

  it('desactivar() hace DELETE /profesionales/{id}', async () => {
    const promesa = service.desactivar(3);
    const req = http.expectOne('/profesionales/3');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_profesional: 3, activo: false });
    expect((await promesa).activo).toBe(false);
  });

  it('crearCuenta() hace POST /profesionales/{id}/cuenta', async () => {
    const promesa = service.crearCuenta(3, 'prof@peludos.com', 'ClaveSegura1');
    const req = http.expectOne('/profesionales/3/cuenta');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ correo_electronico: 'prof@peludos.com', contrasena: 'ClaveSegura1' });
    req.flush({ id_profesional: 3, id_usuario: 9 });
    expect((await promesa).id_usuario).toBe(9);
  });
});
