import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { GestorService } from './gestor.service';

describe('GestorService', () => {
  let service: GestorService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(GestorService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('miFicha() pide GET /gestores/me', async () => {
    const promesa = service.miFicha();
    const req = http.expectOne('/gestores-veterinaria/me');
    req.flush({ id_gestor: 1, id_veterinaria: 2, nombre_completo: 'Rocio Encargada', activo: true });
    expect((await promesa).id_veterinaria).toBe(2);
  });
});
