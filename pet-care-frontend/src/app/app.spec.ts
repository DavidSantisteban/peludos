import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { App } from './app';
import { routes } from './app.routes';
import { adminGuard } from './core/guards';

describe('App', () => {
  beforeEach(async () => {
    localStorage.removeItem('peludos_token');
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter(routes), provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('instancia el root (solo router-outlet)', () => {
    const fixture = TestBed.createComponent(App);
    expect(fixture.componentInstance).toBeTruthy();
  });

  it('declara las rutas de la fase F1', () => {
    const paths = routes.map((r) => r.path);
    expect(paths).toContain('login');
    expect(paths).toContain('registro');
    // 'admin' es hijo del shell (ruta ''), protegido por adminGuard.
    const shellChildren = routes.find((r) => r.path === '')?.children ?? [];
    expect(shellChildren.map((r) => r.path)).toContain('admin');
    expect(shellChildren.find((r) => r.path === 'admin')?.canActivate).toContain(adminGuard);
  });
});
