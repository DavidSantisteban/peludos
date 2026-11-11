import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Home } from './home';
import { AuthService } from '../../core/auth.service';

function usuario(rol: string, nombre = 'Ana Veterinaria') {
  return { id_usuario: 2, nombre_completo: nombre, rol, correo_electronico: `${rol}@t.com` };
}

describe('Home - una vista por rol', () => {
  function montar(rol: string): ComponentFixture<Home> {
    TestBed.configureTestingModule({
      imports: [Home],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { usuario: () => usuario(rol) } },
      ],
    });
    const caja = TestBed.createComponent(Home);
    caja.detectChanges();
    return caja;
  }

  function enlaces(html: HTMLElement): string[] {
    // href, no el atributo routerlink: la directiva RouterLink genera el
    // href; si el import falta, el link se ve pero no navega.
    return Array.from(html.querySelectorAll('a')).map((a) => a.getAttribute('href') ?? '');
  }

  it('el cliente ve sus 4 accesos reales, sin la copy de scaffolding', () => {
    const html = (montar('cliente').nativeElement as HTMLElement);
    const rutas = enlaces(html);
    expect(rutas).toContain('/mascotas');
    expect(rutas).toContain('/tienda');
    expect(rutas).toContain('/citas');
    expect(rutas).toContain('/pedidos');
    expect(html.textContent).not.toContain('Llega en la fase F2');
    expect(html.textContent).not.toContain('Tu sesión funciona');
  });

  it('el profesional ve su consultorio y los pedidos de su veterinaria, no el home del cliente', () => {
    const html = (montar('profesional').nativeElement as HTMLElement);
    const rutas = enlaces(html);
    expect(rutas).toContain('/profesional');
    expect(rutas).toContain('/profesional/pedidos');
    expect(rutas).not.toContain('/mascotas');
    expect(html.textContent).toContain('Mi consultorio');
  });

  it('el administrador va directo al panel', () => {
    const html = (montar('administrador').nativeElement as HTMLElement);
    const rutas = enlaces(html);
    expect(rutas).toContain('/admin');
    expect(html.textContent).toContain('Ir al panel de administración');
  });
});
