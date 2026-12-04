import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { ProfesionalPortal } from './profesional';
import { ProfesionalService } from './profesional.service';
import { ReferenciasService } from '../../core/referencias.service';
import { ProfesionalPerfil } from './profesional.models';
import { Cita } from '../citas/cita.models';
import { toISOlokal } from '../citas/fecha';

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

function ficha(over: Partial<ProfesionalPerfil> = {}): ProfesionalPerfil {
  return {
    id_profesional: 1,
    id_veterinaria: 1,
    nombre_completo: 'Dra. Ana Rios',
    especialidad: 'Medicina general',
    numero_registro_profesional: 'REG-1',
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

describe('ProfesionalPortal - agenda del dia', () => {
  let cambiarEstadoLlamadas: string[];

  function montar(fichaData: ProfesionalPerfil, citas: Cita[]): ComponentFixture<ProfesionalPortal> {
    cambiarEstadoLlamadas = [];
    TestBed.configureTestingModule({
      imports: [ProfesionalPortal],
      providers: [
        provideRouter([]),
        {
          provide: ProfesionalService,
          useValue: {
            miFicha: () => Promise.resolve(fichaData),
            citasAsignadas: () => Promise.resolve(citas),
            cambiarEstado: (idCita: number, estado: string) => {
              cambiarEstadoLlamadas.push(`${idCita}->${estado}`);
              return Promise.resolve({ ...cita({ id_cita: idCita, estado }) });
            },
          },
        },
        {
          provide: ReferenciasService,
          useValue: {
            asegurar: () => Promise.resolve(),
            nombreVeterinaria: () => 'Vet Central',
          },
        },
      ],
    });
    return TestBed.createComponent(ProfesionalPortal);
  }

  async function cargado(caja: ComponentFixture<ProfesionalPortal>): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  it('la agenda de hoy muestra la cita con la hora grande y el nombre de la mascota', async () => {
    const caja = montar(ficha(), [
      cita({ id_cita: 1, fecha_cita: hoyA('16:00'), mascota_nombre: 'Mishi' }),
      cita({ id_cita: 2, fecha_cita: enDias(2), mascota_nombre: 'Firulais' }),
    ]);
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Agenda de hoy');
    expect(texto).toContain('16:00');
    expect(texto).toContain('Mishi');
    // la cita de otros dias no entra a la agenda
    expect(texto.indexOf('Firulais')).toBeGreaterThan(texto.indexOf('Agenda de hoy'));
  });

  it('ordena la agenda por hora de llegada', async () => {
    const caja = montar(ficha(), [
      cita({ id_cita: 1, fecha_cita: hoyA('15:00') }),
      cita({ id_cita: 2, fecha_cita: hoyA('09:30') }),
      cita({ id_cita: 3, fecha_cita: hoyA('11:00') }),
    ]);
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto.indexOf('09:30')).toBeLessThan(texto.indexOf('11:00'));
    expect(texto.indexOf('11:00')).toBeLessThan(texto.indexOf('15:00'));
  });

  it('las citas completadas o canceladas no aparecen en la agenda', async () => {
    const caja = montar(ficha(), [
      cita({ id_cita: 1, estado: 'completada', fecha_cita: hoyA('10:00') }),
      cita({ id_cita: 2, estado: 'cancelada', fecha_cita: hoyA('12:00') }),
    ]);
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('No tienes citas para hoy');
  });

  it('sin nombre del backend muestra el fallback Mascota #N', async () => {
    const caja = montar(ficha(), [cita({ mascota_nombre: null })]);
    await cargado(caja);

    expect((caja.nativeElement as HTMLElement).textContent).toContain('Mascota #10');
  });

  it('confirmar desde la agenda cambia el estado de la cita', async () => {
    const caja = montar(ficha(), [cita({ id_cita: 7, estado: 'programada', fecha_cita: hoyA('10:00') })]);
    await cargado(caja);

    const boton = Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.includes('Confirmar'),
    ) as HTMLButtonElement;
    expect(boton).toBeTruthy();
    boton.click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(cambiarEstadoLlamadas).toEqual(['7->confirmada']);
    expect((caja.nativeElement as HTMLElement).textContent).toContain('confirmada');
  });
});
