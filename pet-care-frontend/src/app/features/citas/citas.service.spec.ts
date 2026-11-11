import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { CitasService } from './citas.service';

describe('CitasService', () => {
  let service: CitasService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(CitasService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('listar() pide GET /citas-veterinarias', async () => {
    const promesa = service.listar();
    const req = http.expectOne('/citas-veterinarias');
    expect(req.request.method).toBe('GET');
    req.flush([]);
    expect(await promesa).toEqual([]);
  });

  it('crear() hace POST /citas-veterinarias', async () => {
    const datos = {
      id_mascota: 1,
      id_profesional: 2,
      id_veterinaria: 3,
      fecha_cita: '2026-11-20T10:00',
      motivo: 'Control',
    };
    const promesa = service.crear(datos as never);
    const req = http.expectOne('/citas-veterinarias');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual(datos);
    req.flush({ id_cita: 4, ...datos, estado: 'programada' });
    expect((await promesa).id_cita).toBe(4);
  });

  it('enviar() arma el payload de mensaje con cita', async () => {
    const promesa = service.enviar(9, 4, 'hola');
    const req = http.expectOne('/mensajes');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({
      id_usuario_destinatario: 9,
      id_cita: 4,
      contenido: 'hola',
    });
    req.flush({ id_mensaje: 12, ...req.request.body, leido: false });
    expect((await promesa).id_mensaje).toBe(12);
  });

  it('contactoDe() y conversacionDeCita() usan los paths reales', async () => {
    const p1 = service.contactoDe(4);
    const p2 = service.conversacionDeCita(4);
    http.expectOne('/citas-veterinarias/4/contacto').flush({
      id_cita: 4,
      id_usuario_cliente: 1,
      id_usuario_profesional: 2,
      id_profesional: 5,
      id_veterinaria: 3,
    });
    http.expectOne('/mensajes/cita/4').flush([]);
    expect((await p1).id_usuario_profesional).toBe(2);
    expect(await p2).toEqual([]);
  });

  it('noLeidos() extrae el numero del body', async () => {
    const promesa = service.noLeidos();
    http.expectOne('/mensajes/no-leidos').flush({ no_leidos: 7 });
    expect(await promesa).toBe(7);
  });
});
