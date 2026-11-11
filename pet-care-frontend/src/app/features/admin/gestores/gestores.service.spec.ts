import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminGestoresService } from './gestores.service';

describe('AdminGestoresService', () => {
  let service: AdminGestoresService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminGestoresService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /gestores', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/gestores-veterinaria');
    req.flush([{ id_gestor: 1 }, { id_gestor: 2 }]);
    expect((await promesa).length).toBe(2);
  });

  it('crear() hace POST /gestores', async () => {
    const promesa = service.crear({ id_veterinaria: 2, nombre_completo: 'Rocio Encargada' });
    const req = http.expectOne('/gestores-veterinaria');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ id_veterinaria: 2, nombre_completo: 'Rocio Encargada' });
    req.flush({ id_gestor: 1, ...req.request.body, activo: true });
    expect((await promesa).id_gestor).toBe(1);
  });

  it('editar() hace PATCH /gestores/{id}', async () => {
    const promesa = service.editar(1, { telefono: '+56 9 1111 2222' });
    const req = http.expectOne('/gestores-veterinaria/1');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ telefono: '+56 9 1111 2222' });
    req.flush({ id_gestor: 1, telefono: '+56 9 1111 2222' });
    expect((await promesa).telefono).toBe('+56 9 1111 2222');
  });

  it('desactivar() hace DELETE /gestores/{id}', async () => {
    const promesa = service.desactivar(1);
    const req = http.expectOne('/gestores-veterinaria/1');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_gestor: 1, activo: false });
    expect((await promesa).activo).toBe(false);
  });

  it('crearCuenta() hace POST /gestores/{id}/cuenta', async () => {
    const promesa = service.crearCuenta(1, 'gestor@peludos.com', 'ClaveSegura1');
    const req = http.expectOne('/gestores-veterinaria/1/cuenta');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ correo_electronico: 'gestor@peludos.com', contrasena: 'ClaveSegura1' });
    req.flush({ id_gestor: 1, id_usuario: 9 });
    expect((await promesa).id_usuario).toBe(9);
  });

  it('veterinarias() pide GET /veterinarias (select del form)', async () => {
    const promesa = service.veterinarias();
    const req = http.expectOne('/veterinarias');
    req.flush([{ id_veterinaria: 2, nombre_comercial: 'Vet Central' }]);
    expect((await promesa)[0].nombre_comercial).toBe('Vet Central');
  });
});
