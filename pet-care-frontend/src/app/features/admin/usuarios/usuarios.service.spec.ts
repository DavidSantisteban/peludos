import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AdminUsuariosService } from './usuarios.service';

describe('AdminUsuariosService', () => {
  let service: AdminUsuariosService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AdminUsuariosService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /usuarios con limit y filtros', async () => {
    const promesa = service.listar({ rol: 'cliente', activo: false, skip: 10 });
    const req = http.expectOne('/usuarios?rol=cliente&activo=false&skip=10&limit=100');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_usuario: 1, rol: 'cliente' }]);
    expect((await promesa)[0].id_usuario).toBe(1);
  });

  it('listar() sin filtros pide limit=100', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/usuarios?limit=100');
    req.flush([]);
    expect(await promesa).toEqual([]);
  });

  it('cambiarActivo() hace PATCH /usuarios/{id}/activo', async () => {
    const promesa = service.cambiarActivo(5, false);
    const req = http.expectOne('/usuarios/5/activo');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ activo: false });
    req.flush({ id_usuario: 5, activo: false });
    expect((await promesa).activo).toBe(false);
  });

  it('cambiarRol() hace PATCH /usuarios/{id}/rol', async () => {
    const promesa = service.cambiarRol(5, 'administrador');
    const req = http.expectOne('/usuarios/5/rol');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ rol: 'administrador' });
    req.flush({ id_usuario: 5, rol: 'administrador' });
    expect((await promesa).rol).toBe('administrador');
  });
});
