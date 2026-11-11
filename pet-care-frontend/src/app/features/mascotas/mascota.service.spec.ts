import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { MascotasService } from './mascota.service';

describe('MascotasService', () => {
  let service: MascotasService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(MascotasService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /mascotas/me', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/mascotas/me');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_mascota: 1, nombre: 'Luna' }]);
    expect(await promesa).toEqual([{ id_mascota: 1, nombre: 'Luna' }]);
  });

  it('crear() hace POST /mascotas con el payload', async () => {
    const payload = {
      nombre: 'Luna',
      especie: 'Perro',
      raza: 'Kelpie',
      sexo: 'hembra',
      fecha_nacimiento: '2024-03-01',
      peso_kg: 12.5,
      color_mascota: 'Marrón',
    };
    const promesa = service.crear(payload);
    const req = http.expectOne('/mascotas');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(payload);
    req.flush({ id_mascota: 7, ...payload });
    expect((await promesa).id_mascota).toBe(7);
  });

  it('desactivar() hace DELETE /mascotas/{id}', async () => {
    const promesa = service.desactivar(7);
    const req = http.expectOne('/mascotas/7');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_mascota: 7, activo: false });
    expect((await promesa).activo).toBe(false);
  });
});
