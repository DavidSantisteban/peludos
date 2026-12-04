import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { ReferenciasService } from './referencias.service';

describe('ReferenciasService - nombres para las fichas de citas', () => {
  let http: HttpTestingController;
  let service: ReferenciasService;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
    service = TestBed.inject(ReferenciasService);
  });

  afterEach(() => http.verify());

  it('resuelve id -> nombre y usa el fallback #N si falta', async () => {
    const promesa = service.asegurar();
    http.expectOne('/veterinarias').flush([
      { nombre_comercial: 'Veterinaria Central', id_veterinaria: 1, activo: true },
      { nombre_comercial: 'Clinica Rincón', id_veterinaria: 2, activo: true },
    ]);
    http.expectOne('/profesionales').flush([
      {
        id_profesional: 1,
        nombre_completo: 'Ana Veterinaria',
        especialidad: 'Medicina General',
        id_veterinaria: 1,
        activo: true,
      },
    ]);
    await promesa;

    expect(service.nombreVeterinaria(1)).toBe('Veterinaria Central');
    expect(service.nombreVeterinaria(2)).toBe('Clinica Rincón');
    expect(service.nombreProfesional(1)).toBe('Ana Veterinaria');
    // profesional desactivado o veterinaria borrada: referencia visible.
    expect(service.nombreProfesional(99)).toBe('Profesional #99');
    expect(service.nombreVeterinaria(99)).toBe('Veterinaria #99');
  });

  it('carga una sola vez: la segunda llamada no repite los pedidos', async () => {
    const primera = service.asegurar();
    http.expectOne('/veterinarias').flush([]);
    http.expectOne('/profesionales').flush([]);
    await primera;

    await service.asegurar();
    // http.verify() del afterEach falla si hubo pedidos de mas.
  });

  it('si la carga falla, un reintento vuelve a pedir los listados', async () => {
    const primera = service.asegurar();
    http.expectOne('/veterinarias').flush('boom', { status: 500, statusText: 'Server Error' });
    http.expectOne('/profesionales').flush([]);
    await primera;

    const segunda = service.asegurar();
    http.expectOne('/veterinarias').flush([{ nombre_comercial: 'Vet', id_veterinaria: 5, activo: true }]);
    http.expectOne('/profesionales').flush([]);
    await segunda;

    expect(service.nombreVeterinaria(5)).toBe('Vet');
  });

  it('limpiar() invalida la cache y fuerza recarga en el siguiente asegurar()', async () => {
    const primera = service.asegurar();
    http.expectOne('/veterinarias').flush([{ nombre_comercial: 'Vet A', id_veterinaria: 1, activo: true }]);
    http.expectOne('/profesionales').flush([]);
    await primera;
    expect(service.nombreVeterinaria(1)).toBe('Vet A');

    service.limpiar();
    expect(service.nombreVeterinaria(1)).toBe('Veterinaria #1');

    const segunda = service.asegurar();
    http.expectOne('/veterinarias').flush([{ nombre_comercial: 'Vet B', id_veterinaria: 1, activo: true }]);
    http.expectOne('/profesionales').flush([]);
    await segunda;
    expect(service.nombreVeterinaria(1)).toBe('Vet B');
  });
});
