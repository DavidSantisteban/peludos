import { TestBed } from '@angular/core/testing';
import { HttpClient, provideHttpClient, withInterceptors } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { firstValueFrom } from 'rxjs';
import { apiPrefixInterceptor } from './api-prefix.interceptor';

describe('apiPrefixInterceptor', () => {
  let http: HttpClient;
  let ctrl: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(withInterceptors([apiPrefixInterceptor])),
        provideHttpClientTesting(),
      ],
    });
    http = TestBed.inject(HttpClient);
    ctrl = TestBed.inject(HttpTestingController);
  });

  afterEach(() => ctrl.verify());

  it('antepone /api a rutas relativas', async () => {
    const p = firstValueFrom(http.get('/mascotas/me'));
    const req = ctrl.expectOne('/api/mascotas/me');
    req.flush([]);
    expect(await p).toEqual([]);
  });

  it('no duplica /api ni toca URLs absolutas', async () => {
    const p1 = firstValueFrom(http.get('/api/health'));
    ctrl.expectOne('/api/health').flush({});
    await p1;

    const p2 = firstValueFrom(http.get('https://ejemplo.com/x'));
    ctrl.expectOne('https://ejemplo.com/x').flush({});
    await p2;
  });
});
