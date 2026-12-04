import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { AgendaClinica } from './agenda';
import { AgendaService } from './agenda.service';
import { PersonalService } from '../personal/personal.service';
import { GestorService, FichaGestor } from '../gestor.service';
import { ReferenciasService } from '../../../core/referencias.service';
import { Cita } from '../../citas/cita.models';
import { toISOlokal } from '../../citas/fecha';

/** fecha ISO local de hoy a la hora dada (09:00 por defecto). */
function hoyA(hora = '09:00'): string {
  const iso = toISOlokal(new Date()).slice(0, 10);
  return `${iso}T${hora}:00`;
}

/** fecha ISO local relativa a hoy en dias. */
function enDias(dias: number, hora = '10:00'): string {
  const d = new Date();
  d.setDate(d.getDate() + dias);
  return `${toISOlokal(d).slice(0, 10)}T${hora}:00`;
}

function ficha(over: Partial<FichaGestor> = {}): FichaGestor {
  return {
    id_gestor: 1,
    id_veterinaria: 1,
    nombre_completo: 'Rocio Encargada',
    activo: true,
    ...over,
  };
}

function cita(over: Partial<Cita> = {}): Cita {
  return {
    id_cita: 1,
    id_mascota: 10,
    id_profesional: 1,
    id_veterinaria: 1,
    fecha_cita: hoyA(),
    motivo: 'Control anual',
    estado: 'confirmada',
    fecha_creacion: hoyA(),
    mascota_nombre: 'Mishi',
    ...over,
  };
}

describe('AgendaClinica - recepcion de la clinica', () => {
  let estadoLlamadas: string[];
  let reprogramarLlamadas: [number, string][];
  let reasignarLlamadas: [number, number][];

  function montar(
    citas: Cita[],
    equipo = [
      { id_profesional: 1, id_veterinaria: 1, nombre_completo: 'Ana Vet', especialidad: 'medicina general', numero_registro_profesional: 'REG-1', activo: true },
      { id_profesional: 2, id_veterinaria: 1, nombre_completo: 'Elena Ruiz', especialidad: 'cirugia', numero_registro_profesional: 'REG-2', activo: true },
    ],
  ): ComponentFixture<AgendaClinica> {
    estadoLlamadas = [];
    reprogramarLlamadas = [];
    reasignarLlamadas = [];
    TestBed.configureTestingModule({
      imports: [AgendaClinica],
      providers: [
        provideRouter([]),
        { provide: GestorService, useValue: { miFicha: () => Promise.resolve(ficha()) } },
        {
          provide: AgendaService,
          useValue: {
            agenda: () => Promise.resolve(citas),
            cambiarEstado: (idCita: number, estado: string) => {
              estadoLlamadas.push(`${idCita}->${estado}`);
              return Promise.resolve({ ...cita({ id_cita: idCita, estado }) });
            },
            reprogramar: (idCita: number, fechaCita: string) => {
              reprogramarLlamadas.push([idCita, fechaCita]);
              return Promise.resolve({ ...cita({ id_cita: idCita, fecha_cita: fechaCita }) });
            },
            reasignar: (idCita: number, idProfesional: number) => {
              reasignarLlamadas.push([idCita, idProfesional]);
              return Promise.resolve({ ...cita({ id_cita: idCita, id_profesional: idProfesional }) });
            },
          },
        },
        { provide: PersonalService, useValue: { listar: () => Promise.resolve(equipo) } },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: () => 'Vet Central',
            nombreProfesional: (id: number) => `Profesional ${id}`,
          },
        },
      ],
    });
    return TestBed.createComponent(AgendaClinica);
  }

  async function cargado(caja: ComponentFixture<AgendaClinica>): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  it('muestra la agenda de hoy con la hora grande y separa las proximas', async () => {
    const caja = montar([
      cita({ id_cita: 1, fecha_cita: hoyA('16:00'), mascota_nombre: 'Mishi' }),
      cita({ id_cita: 2, fecha_cita: enDias(2), mascota_nombre: 'Firulais' }),
    ]);
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Hoy');
    expect(texto).toContain('16:00');
    expect(texto).toContain('Mishi');
    // la cita de otros dias vive en Proximas, no en Hoy
    expect(texto.indexOf('Firulais')).toBeGreaterThan(texto.indexOf('Próximas'));
  });

  it('el gestor ve todas las citas, no solo las propias', async () => {
    // tres citas de dos profesionales distintos: la vista de recepcion las
    // muestra todas
    const caja = montar([
      cita({ id_cita: 1, id_profesional: 1, fecha_cita: hoyA('09:00') }),
      cita({ id_cita: 2, id_profesional: 2, fecha_cita: hoyA('10:00'), estado: 'programada' }),
      cita({ id_cita: 3, id_profesional: 1, fecha_cita: enDias(1), estado: 'programada' }),
    ]);
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Mishi');
    expect(texto).toContain('Profesional 1');
    expect(texto).toContain('Profesional 2');
  });

  it('confirmar una cita cambia su estado', async () => {
    const caja = montar([cita({ id_cita: 7, estado: 'programada', fecha_cita: hoyA('10:00') })]);
    await cargado(caja);

    const boton = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.includes('Confirmar'),
    ) as HTMLButtonElement;
    expect(boton).toBeTruthy();
    boton.click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(estadoLlamadas).toEqual(['7->confirmada']);
    expect((caja.nativeElement as HTMLElement).textContent).toContain('confirmada');
  });

  it('reprogramar guarda la nueva fecha por PATCH', async () => {
    const caja = montar([cita({ id_cita: 5, estado: 'programada', fecha_cita: enDias(1) })]);
    await cargado(caja);

    const boton = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.includes('Reprogramar'),
    ) as HTMLButtonElement;
    boton.click();
    await caja.detectChanges();

    (caja.componentInstance as AgendaClinica).fechaEditor = '2026-12-01T15:30';
    const guardar = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Guardar',
    ) as HTMLButtonElement;
    guardar.click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(reprogramarLlamadas).toEqual([[5, new Date('2026-12-01T15:30').toISOString()]]);
    expect(reasignarLlamadas).toEqual([]);
  });

  it('reasignar guarda el profesional elegido por PATCH', async () => {
    const caja = montar([cita({ id_cita: 5, estado: 'programada', fecha_cita: enDias(1) })]);
    await cargado(caja);

    const boton = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.includes('Reasignar'),
    ) as HTMLButtonElement;
    boton.click();
    await caja.detectChanges();

    (caja.componentInstance as AgendaClinica).profesionalEditor = 2;
    const guardar = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Guardar',
    ) as HTMLButtonElement;
    guardar.click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(reasignarLlamadas).toEqual([[5, 2]]);
    expect(reprogramarLlamadas).toEqual([]);
  });
});
