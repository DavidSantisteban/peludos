import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ResenasService } from './resenas.service';

describe('ResenasService', () => {
  let service: ResenasService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(ResenasService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('crear() hace POST /resenas con calificacion, comentario e id_pedido', async () => {
    const promesa = service.crear(1, 5, 'Excelente servicio', 3);
    const req = http.expectOne('/resenas');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      id_veterinaria: 1,
      calificacion: 5,
      comentario: 'Excelente servicio',
      id_pedido: 3,
    });
    req.flush({ id_resena: 9, calificacion: 5 });
    expect((await promesa).id_resena).toBe(9);
  });

  it('crear() omite comentario vacio e id_pedido undefined', async () => {
    const promesa = service.crear(1, 3);
    const req = http.expectOne('/resenas');
    expect(req.request.body).toEqual({ id_veterinaria: 1, calificacion: 3 });
    req.flush({ id_resena: 10 });
    await promesa;
  });

  it('porVeterinaria() pide GET /resenas/veterinaria/{id}', async () => {
    const promesa = service.porVeterinaria(2);
    const req = http.expectOne('/resenas/veterinaria/2');
    expect(req.request.method).toBe('GET');
    req.flush([{ id_resena: 1, id_veterinaria: 2, calificacion: 4 }]);
    expect((await promesa)[0].id_veterinaria).toBe(2);
  });

  it('actualizar() hace PATCH /resenas/{id} con los campos enviados', async () => {
    const promesa = service.actualizar(9, { calificacion: 2, comentario: 'mejoró' });
    const req = http.expectOne('/resenas/9');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body).toEqual({ calificacion: 2, comentario: 'mejoró' });
    req.flush({ id_resena: 9, calificacion: 2 });
    expect((await promesa).calificacion).toBe(2);
  });

  it('quitar() hace DELETE /resenas/{id} (baja logica, devuelve la resena)', async () => {
    const promesa = service.quitar(9);
    const req = http.expectOne('/resenas/9');
    expect(req.request.method).toBe('DELETE');
    req.flush({ id_resena: 9, activo: false });
    expect((await promesa).activo).toBe(false);
  });
});
