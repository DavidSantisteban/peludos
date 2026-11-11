import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { SaludService } from './salud.service';

describe('SaludService', () => {
  let service: SaludService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(SaludService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('vacunas() pide GET /vacunas', async () => {
    const promesa = service.vacunas();
    const req = http.expectOne('/vacunas');
    expect(req.request.method).toBe('GET');
    req.flush([]);
    expect(await promesa).toEqual([]);
  });

  it('crearVacuna() hace POST /vacunas', async () => {
    const datos = {
      id_mascota: 1,
      nombre_vacuna: 'Rabia',
      fecha_aplicacion: '2026-01-10',
      numero_dosis: 2,
    };
    const promesa = service.crearVacuna(datos as never);
    const req = http.expectOne('/vacunas');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush({ id_vacuna: 9, ...datos });
    expect((await promesa).id_vacuna).toBe(9);
  });

  it('borrarVacuna() hace DELETE /vacunas/{id} (204, sin cuerpo)', async () => {
    const promesa = service.borrarVacuna(5);
    const req = http.expectOne('/vacunas/5');
    expect(req.request.method).toBe('DELETE');
    req.flush(null, { status: 204, statusText: 'No Content' });
    expect(await promesa).toBeNull();
  });

  it('medicamentos() y recordatorios() usan los paths correctos', async () => {
    const prmMed = service.medicamentos();
    const prmRec = service.recordatorios();
    http.expectOne('/medicamentos').flush([]);
    http.expectOne('/recordatorios').flush([]);
    expect(await prmMed).toEqual([]);
    expect(await prmRec).toEqual([]);
  });
});
