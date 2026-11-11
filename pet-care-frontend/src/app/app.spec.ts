import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { App } from './app';
import { routes } from './app.routes';
import { adminGuard, gestorGuard } from './core/guards';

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

  it('declara el portal del gestor, protegido por gestorGuard', () => {
    const shellChildren = routes.find((r) => r.path === '')?.children ?? [];
    const gestor = shellChildren.find((r) => r.path === 'gestor');
    expect(gestor).toBeDefined();
    expect(gestor?.canActivate).toContain(gestorGuard);
    expect((gestor?.children ?? []).map((r) => r.path)).toEqual([
      '',
      'personal',
      'catalogo',
      'pedidos',
    ]);
  });
});
