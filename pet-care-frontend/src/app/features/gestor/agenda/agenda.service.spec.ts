import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { AgendaService } from './agenda.service';

describe('AgendaService', () => {
  let service: AgendaService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(AgendaService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('agenda() pide GET /citas-veterinarias/clinica', async () => {
    const promesa = service.agenda();
    const req = http.expectOne('/citas-veterinarias/clinica');
    req.flush([{ id_cita: 5 }, { id_cita: 9 }]);
    expect((await promesa).length).toBe(2);
  });

  it('cambiarEstado() hace PATCH /citas-veterinarias/{id}/estado', async () => {
    const promesa = service.cambiarEstado(5, 'confirmada');
    const req = http.expectOne('/citas-veterinarias/5/estado');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ estado: 'confirmada' });
    req.flush({ id_cita: 5, estado: 'confirmada' });
    expect((await promesa).estado).toBe('confirmada');
  });

  it('reprogramar() envia solo la fecha en PATCH /citas-veterinarias/{id}', async () => {
    const promesa = service.reprogramar(5, '2026-11-20T10:30');
    const req = http.expectOne('/citas-veterinarias/5');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ fecha_cita: '2026-11-20T10:30' });
    req.flush({ id_cita: 5, fecha_cita: '2026-11-20T10:30:00' });
    expect((await promesa).fecha_cita).toContain('2026-11-20');
  });

  it('reasignar() envia solo el profesional en PATCH /citas-veterinarias/{id}', async () => {
    const promesa = service.reasignar(5, 7);
    const req = http.expectOne('/citas-veterinarias/5');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ id_profesional: 7 });
    req.flush({ id_cita: 5, id_profesional: 7 });
    expect((await promesa).id_profesional).toBe(7);
  });
});
