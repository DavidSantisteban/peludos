import { TestBed, ComponentFixture } from '@angular/core/testing';
import { TimelineSalud } from './timeline-salud';
import { SaludService } from '../salud.service';
import { Vacuna, Medicamento, Recordatorio } from '../salud.models';

/** fecha relativa a hoy: negativo = dias pasados. conHora = ISO con hora. */
function fecha(dias: number, conHora = false): string {
  const d = new Date();
  d.setDate(d.getDate() + dias);
  d.setHours(conHora ? 9 : 0, 0, 0, 0);
  return conHora ? d.toISOString() : d.toISOString().slice(0, 10);
}

function vacuna(over: Partial<Vacuna> = {}): Vacuna {
  return {
    id_mascota: 1,
    nombre_vacuna: 'Rabia',
    fecha_aplicacion: fecha(-10),
    fecha_proxima_dosis: null,
    numero_dosis: 1,
    lote: null,
    veterinario_nombre: null,
    ...over,
  };
}

function medicamento(over: Partial<Medicamento> = {}): Medicamento {
  return {
    id_mascota: 1,
    nombre_medicamento: 'Antibiótico',
    fecha_inicio: fecha(5),
    fecha_fin: null,
    dosis: null,
    unidad_medida: null,
    frecuencia_administracion: null,
    observaciones: null,
    ...over,
  };
}

function recordatorio(over: Partial<Recordatorio> = {}): Recordatorio {
  return {
    id_mascota: 1,
    titulo: 'Desparasitación',
    descripcion: null,
    tipo: 'desparasitación',
    fecha_programada: fecha(-2, true),
    frecuencia: null,
    notificado: false,
    fecha_notificacion: null,
    ...over,
  };
}

describe('TimelineSalud - linea de tiempo de la mascota', () => {
  function montar(datos: {
    vacunas?: Vacuna[];
    medicamentos?: Medicamento[];
    recordatorios?: Recordatorio[];
    rechazar?: boolean;
  }): ComponentFixture<TimelineSalud> {
    TestBed.configureTestingModule({
      providers: [
        {
          provide: SaludService,
          useValue: {
            vacunas: () => (datos.rechazar ? Promise.reject(new Error('boom')) : Promise.resolve(datos.vacunas ?? [])),
            medicamentos: () => Promise.resolve(datos.medicamentos ?? []),
            recordatorios: () => Promise.resolve(datos.recordatorios ?? []),
          },
        },
      ],
    });
    const caja = TestBed.createComponent(TimelineSalud);
    caja.componentRef.setInput('idMascota', 1);
    caja.detectChanges();
    return caja;
  }

  async function cargado(caja: ComponentFixture<TimelineSalud>): Promise<void> {
    await caja.detectChanges();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
  }

  it('combina vacunas, medicamentos y recordatorios separando proximos e historial', async () => {
    const caja = montar({
      vacunas: [vacuna({ nombre_vacuna: 'Rabia', lote: 'L123', veterinario_nombre: 'Dra. Ana', fecha_proxima_dosis: fecha(20) })],
      medicamentos: [medicamento({ dosis: '5 mg', frecuencia_administracion: 'cada 8 h' })],
      recordatorios: [recordatorio({ titulo: 'Desparasitación interna' })],
    });
    await cargado(caja);

    const html = caja.nativeElement as HTMLElement;
    const texto = html.textContent ?? '';
    expect(texto).toContain('Próximos');
    expect(texto).toContain('Historial');
    // el vencido va primero en proximos, luego el medicamento, luego la dosis
    expect(texto.indexOf('Desparasitación interna')).toBeLessThan(texto.indexOf('Antibiótico'));
    expect(texto.indexOf('Antibiótico')).toBeLessThan(texto.indexOf('próxima dosis'));
    // el recordatorio vencido se marca en rojo
    expect(texto).toContain('Vencido');
    // el historial muestra la vacuna con su detalle
    expect(texto).toContain('Rabia aplicada');
    expect(texto).toContain('Lote L123');
    expect(texto).toContain('Dra. Ana');
  });

  it('solo muestra los eventos de la mascota pedida', async () => {
    const caja = montar({
      vacunas: [vacuna({ id_mascota: 2, nombre_vacuna: 'Triple felina' })],
    });
    await cargado(caja);

    expect((caja.nativeElement as HTMLElement).textContent).not.toContain('Triple felina');
    expect((caja.nativeElement as HTMLElement).textContent).toContain('Sin eventos de salud todavía');
  });

  it('un proximo medicamento con fecha de fin genera su evento de cierre', async () => {
    const caja = montar({
      medicamentos: [medicamento({ fecha_fin: fecha(15) })],
    });
    await cargado(caja);

    expect((caja.nativeElement as HTMLElement).textContent).toContain('fin del tratamiento');
  });

  it('si la API falla muestra el aviso sin romper la seccion', async () => {
    const caja = montar({ rechazar: true });
    await cargado(caja);

    expect((caja.nativeElement as HTMLElement).textContent).toContain('No se pudo cargar la línea de tiempo');
  });

  it('un recordatorio vencido pero ya notificado pasa al historial y no se marca vencido', async () => {
    const caja = montar({
      recordatorios: [recordatorio({ titulo: 'Pipeta completada', notificado: true })],
    });
    await cargado(caja);

    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Pipeta completada');
    expect(texto).not.toContain('Vencido');
    expect(texto).toContain('Historial');
  });
});
