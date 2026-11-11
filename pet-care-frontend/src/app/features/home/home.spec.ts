import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { Home } from './home';
import { AuthService } from '../../core/auth.service';
import { SaludService } from '../salud/salud.service';
import { CitasService } from '../citas/citas.service';
import { MascotasService } from '../mascotas/mascota.service';
import { ReferenciasService } from '../../core/referencias.service';
import { Recordatorio } from '../salud/salud.models';
import { Cita } from '../citas/cita.models';

function usuario(rol: string, nombre = 'Ana Veterinaria') {
  return { id_usuario: 2, nombre_completo: nombre, rol, correo_electronico: `${rol}@t.com` };
}

/** recordatorio con fecha relativa a hoy: negativo = dias pasados. */
function recordatorio(id: number, dias: number): Recordatorio {
  const fecha = new Date();
  fecha.setDate(fecha.getDate() + dias);
  fecha.setHours(9, 0, 0, 0);
  return {
    id_recordatorio: id,
    id_mascota: 1,
    titulo: `Recordatorio ${id}`,
    descripcion: null,
    tipo: 'salud',
    fecha_programada: fecha.toISOString(),
    frecuencia: null,
    notificado: false,
    fecha_notificacion: null,
  };
}

/** cita con fecha relativa a hoy. */
function cita(id: number, dias: number, estado: string): Cita {
  const fecha = new Date();
  fecha.setDate(fecha.getDate() + dias);
  fecha.setHours(15, 0, 0, 0);
  return {
    id_cita: id,
    id_mascota: 1,
    id_profesional: 1,
    id_veterinaria: 1,
    fecha_cita: fecha.toISOString(),
    motivo: `Motivo ${id}`,
    estado,
    notas: null,
    fecha_creacion: new Date().toISOString(),
  };
}

describe('Home - una vista por rol', () => {
  let llamadasSalud: string[];
  let llamadasCitas: string[];

  function montar(rol: string, recordatorios?: Recordatorio[], citas?: Cita[]): ComponentFixture<Home> {
    llamadasSalud = [];
    llamadasCitas = [];
    TestBed.configureTestingModule({
      imports: [Home],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { usuario: () => usuario(rol) } },
        {
          provide: SaludService,
          useValue: {
            recordatorios: () => {
              llamadasSalud.push('recordatorios');
              return Promise.resolve(recordatorios ?? []);
            },
          },
        },
        {
          provide: CitasService,
          useValue: {
            listar: () => {
              llamadasCitas.push('citas');
              return Promise.resolve(citas ?? []);
            },
          },
        },
        {
          provide: MascotasService,
          useValue: {
            listar: () =>
              Promise.resolve([
                { id_mascota: 1, nombre: 'Firulais' },
                { id_mascota: 2, nombre: 'Mishi' },
              ]),
          },
        },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: (id: number) => `Veterinaria ${id}`,
            nombreProfesional: (id: number) => `Profesional ${id}`,
          },
        },
      ],
    });
    const caja = TestBed.createComponent(Home);
    caja.detectChanges();
    return caja;
  }

  /** el home carga los recordatorios con promesas en ngOnInit: espera el
   * microtask y repinta. */
  async function cargado(): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  let caja: ComponentFixture<Home>;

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

  it('el gestor ve su clinica, no el home del cliente (regresion)', () => {
    const html = (montar('gestor').nativeElement as HTMLElement);
    const rutas = enlaces(html);
    expect(rutas).toContain('/gestor');
    expect(rutas).toContain('/gestor/personal');
    expect(rutas).toContain('/gestor/catalogo');
    expect(rutas).toContain('/gestor/pedidos');
    // nada de accesos de cliente: con esos enlaces el gestor daria 403 o 404
    expect(rutas).not.toContain('/mascotas');
    expect(rutas).not.toContain('/pedidos');
    expect(html.textContent).toContain('Agenda de la clínica');
  });

  it('el cliente ve el bloque de recordatorios con nombre de mascota y urgencia', async () => {
    caja = montar('cliente', [recordatorio(1, -2), recordatorio(2, 3), recordatorio(3, 30)]);
    await cargado();

    const html = caja.nativeElement as HTMLElement;
    expect(html.textContent).toContain('Recordatorios próximos');
    expect(html.textContent).toContain('Firulais · Recordatorio 1');
    expect(html.textContent).toContain('Vencido');
    expect(html.textContent).toContain('Esta semana');
    // el de mas alla queda fuera del orden urgente: el primero es el vencido
    expect(enlaces(html)).toContain('/mascotas/1/salud');
    // ordenados por fecha: el vencido aparece antes
    const texto = html.textContent ?? '';
    expect(texto.indexOf('Recordatorio 1')).toBeLessThan(texto.indexOf('Recordatorio 2'));
  });

  it('sin recordatorios el bloque invita a crear uno desde la ficha', async () => {
    caja = montar('cliente', []);
    await cargado();

    const html = caja.nativeElement as HTMLElement;
    expect(html.textContent).toContain('Sin recordatorios');
    expect(enlaces(html)).toContain('/mascotas');
  });

  it('solo el cliente consulta sus recordatorios', () => {
    montar('profesional');
    expect(llamadasSalud).toEqual([]);
    expect(llamadasCitas).toEqual([]);
  });

  it('el cliente ve la cita futura mas cercana con profesional y veterinaria', async () => {
    caja = montar('cliente', [], [
      cita(7, -5, 'completada'),
      cita(9, 3, 'programada'),
      cita(8, 10, 'programada'),
    ]);
    await cargado();

    const html = caja.nativeElement as HTMLElement;
    expect(html.textContent).toContain('Próxima cita');
    // la completada no cuenta y elige la futura mas cercana (id 9, no el 8)
    expect(html.textContent).toContain('Motivo 9');
    expect(html.textContent).toContain('Firulais');
    expect(html.textContent).toContain('Profesional 1');
    expect(html.textContent).toContain('Veterinaria 1');
    expect(enlaces(html)).toContain('/citas/9');
  });

  it('sin citas futuras el bloque invita a agendar una', async () => {
    caja = montar('cliente', [], [cita(3, -2, 'cancelada')]);
    await cargado();

    const html = caja.nativeElement as HTMLElement;
    expect(html.textContent).toContain('No tienes citas programadas');
    expect(enlaces(html)).toContain('/citas/nueva');
  });

  it('los recordatorios y la cita comparten una sola peticion de mascotas', async () => {
    let llamadasMascotas = 0;
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({
      imports: [Home],
      providers: [
        provideRouter([]),
        { provide: AuthService, useValue: { usuario: () => usuario('cliente') } },
        { provide: SaludService, useValue: { recordatorios: () => Promise.resolve([recordatorio(1, 2)]) } },
        { provide: CitasService, useValue: { listar: () => Promise.resolve([cita(5, 1, 'confirmada')]) } },
        {
          provide: MascotasService,
          useValue: {
            listar: () => {
              llamadasMascotas += 1;
              return Promise.resolve([{ id_mascota: 1, nombre: 'Firulais' }]);
            },
          },
        },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: (id: number) => `Veterinaria ${id}`,
            nombreProfesional: (id: number) => `Profesional ${id}`,
          },
        },
      ],
    });
    caja = TestBed.createComponent(Home);
    await cargado();

    expect(llamadasMascotas).toBe(1);
  });
});
