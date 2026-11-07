import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ProfesionalService } from './profesional.service';

describe('ProfesionalService', () => {
  let service: ProfesionalService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ProfesionalService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('miFicha() pide GET /profesionales/me', async () => {
    const promesa = service.miFicha();
    const req = http.expectOne('/profesionales/me');
    expect(req.request.method).toBe('GET');
    req.flush({ id_profesional: 1, nombre_completo: 'Ana', id_veterinaria: 1, activo: true });
    expect((await promesa).id_profesional).toBe(1);
  });

  it('citasAsignadas() pide GET /citas-veterinarias/mias', async () => {
    const promesa = service.citasAsignadas();
    const req = http.expectOne('/citas-veterinarias/mias');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_cita: 3, estado: 'programada' }]);
    expect((await promesa)[0].id_cita).toBe(3);
  });

  it('cambiarEstado() hace PATCH /citas-veterinarias/{id}/estado con el campo estado', async () => {
    const promesa = service.cambiarEstado(3, 'confirmada');
    const req = http.expectOne('/citas-veterinarias/3/estado');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ estado: 'confirmada' });
    req.flush({ id_cita: 3, estado: 'confirmada' });
    expect((await promesa).estado).toBe('confirmada');
  });
});
