import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { AdminUsuarios } from './usuarios';
import { AdminUsuariosService } from './usuarios.service';
import { AuthService } from '../../../core/auth.service';
import { Usuario } from '../../../core/auth.models';

function usuario(dato: Partial<Usuario>): Usuario {
  return {
    id_usuario: 1,
    nombre_completo: 'Persona Demo',
    correo_electronico: 'demo@t.com',
    rol: 'cliente',
    activo: true,
    ...dato,
  } as Usuario;
}

describe('AdminUsuarios - cambio de rol guiado (opcion B)', () => {
  let caja: ComponentFixture<AdminUsuarios>;
  let service: {
    listar: ReturnType<typeof vi.fn>;
    cambiarActivo: ReturnType<typeof vi.fn>;
    cambiarRol: ReturnType<typeof vi.fn>;
  };

  function montar(lista: Usuario[]): void {
    service = {
      listar: vi.fn().mockResolvedValue(lista),
      cambiarActivo: vi.fn(),
      cambiarRol: vi.fn(),
    };
    TestBed.configureTestingModule({
      imports: [AdminUsuarios],
      providers: [
        provideRouter([]),
        { provide: AdminUsuariosService, useValue: service },
        {
          provide: AuthService,
          useValue: { usuario: () => usuario({ id_usuario: 99, rol: 'administrador' }) },
        },
      ],
    });
    caja = TestBed.createComponent(AdminUsuarios);
  }

  async function cargado(): Promise<void> {
    caja.detectChanges();
    await caja.whenStable();
    caja.detectChanges();
  }

  it('el menu de rol solo ofrece lo que el backend asigna: cliente y administrador', async () => {
    montar([usuario({})]);
    await cargado();

    caja.componentInstance.toggleRol(1);
    caja.detectChanges();

    // scoped al desplegable: la pagina entera menciona profesional/gestor
    // en el filtro y la copy, y eso no es lo que se ofrece a cambiar
    const menu = (caja.nativeElement as HTMLElement).querySelector('div.absolute');
    expect(menu).not.toBeNull();
    const opciones = Array.from(menu!.querySelectorAll('button')).map((b) =>
      (b.textContent ?? '').replace(/\s+/g, ' ').trim(),
    );
    expect(opciones).toEqual(['cliente ✓', 'administrador']);
  });

  it('la caja de guia manda a las fichas de gestores, no muestra el error crudo', async () => {
    montar([usuario({})]);
    await cargado();

    const html = (caja.nativeElement as HTMLElement);
    expect(html.textContent).toContain('no se asignan aquí');
    const rutas = Array.from(html.querySelectorAll('a')).map((a) => a.getAttribute('href') ?? '');
    expect(rutas).toContain('/admin/gestores');
  });
});

describe('AdminUsuarios - desactivar cuenta pide confirmacion', () => {
  let caja: ComponentFixture<AdminUsuarios>;
  let service: {
    listar: ReturnType<typeof vi.fn>;
    cambiarActivo: ReturnType<typeof vi.fn>;
    cambiarRol: ReturnType<typeof vi.fn>;
  };

  function montar(lista: Usuario[]): void {
    service = {
      listar: vi.fn().mockResolvedValue(lista),
      cambiarActivo: vi.fn().mockResolvedValue(usuario({ activo: false })),
      cambiarRol: vi.fn(),
    };
    TestBed.configureTestingModule({
      imports: [AdminUsuarios],
      providers: [
        provideRouter([]),
        { provide: AdminUsuariosService, useValue: service },
        {
          provide: AuthService,
          useValue: { usuario: () => usuario({ id_usuario: 99, rol: 'administrador' }) },
        },
      ],
    });
    caja = TestBed.createComponent(AdminUsuarios);
  }

  async function cargado(): Promise<void> {
    caja.detectChanges();
    await caja.whenStable();
    caja.detectChanges();
  }

  it('desactivar sin confirmar no llama al servicio', async () => {
    const objetivo = usuario({});
    montar([objetivo]);
    await cargado();
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(false);

    await caja.componentInstance.cambiarActivo(objetivo);

    expect(confirmSpy).toHaveBeenCalledOnce();
    expect(service.cambiarActivo).not.toHaveBeenCalled();
  });

  it('desactivar confirmado llama al servicio; reactivar no pregunta', async () => {
    const objetivo = usuario({});
    montar([objetivo]);
    await cargado();
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true);

    await caja.componentInstance.cambiarActivo(objetivo);
    expect(confirmSpy).toHaveBeenCalledOnce();
    expect(service.cambiarActivo).toHaveBeenCalledWith(1, false);

    const inactivo = usuario({ activo: false });
    confirmSpy.mockClear();
    await caja.componentInstance.cambiarActivo(inactivo);
    expect(confirmSpy).not.toHaveBeenCalled();
    expect(service.cambiarActivo).toHaveBeenCalledWith(1, true);
  });
});
