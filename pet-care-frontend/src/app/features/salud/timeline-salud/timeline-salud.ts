import { Component, inject, input, signal } from '@angular/core';
import { SaludService } from '../salud.service';
import { Vacuna, Medicamento, Recordatorio } from '../salud.models';
import { mensajeDeError } from '../../../core/api-error';

/** Un evento de la linea de tiempo de salud de la mascota. */
export interface EventoSalud {
  tipo: 'vacuna' | 'dosis' | 'medicamento' | 'fin-medicamento' | 'recordatorio';
  icono: string;
  titulo: string;
  detalle: string | null;
  fecha: Date;
  /** solo recordatorio con fecha ya pasada: se muestra como urgente. */
  vencido?: boolean;
}

/** Linea de tiempo unificada: vacunas, medicamentos y recordatorios de una
 * mascota, ordenados por fecha (los proximos primero, el historial despues).
 * Las secciones de abajo siguen siendo el lugar para crear/editar; esto es
 * la vista de "cuando le toca que a Firulais". */
@Component({
  selector: 'app-timeline-salud',
  imports: [],
  templateUrl: './timeline-salud.html',
})
export class TimelineSalud {
  private saludService = inject(SaludService);

  /** Mascota sobre la que se muestra la linea de tiempo. */
  idMascota = input.required<number>();

  cargando = signal(true);
  error = signal<string | null>(null);
  proximos = signal<EventoSalud[]>([]);
  historial = signal<EventoSalud[]>([]);

  constructor() {
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const [vacunas, medicamentos, recordatorios] = await Promise.all([
        this.saludService.vacunas(),
        this.saludService.medicamentos(),
        this.saludService.recordatorios(),
      ]);
      // el input llega con el binding; a esta altura ya esta seteado
      const id = this.idMascota();
      const eventos = [
        ...this.eventosDeVacunas(vacunas.filter((v) => v.id_mascota === id)),
        ...this.eventosDeMedicamentos(medicamentos.filter((m) => m.id_mascota === id)),
        ...this.eventosDeRecordatorios(recordatorios.filter((r) => r.id_mascota === id)),
      ];
      this.separar(eventos);
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar la línea de tiempo'));
    } finally {
      this.cargando.set(false);
    }
  }

  /** proximos = fecha futura, o recordatorio vencido (sigue pendiente).
   * historial = lo demas, del mas reciente al mas viejo. */
  private separar(eventos: EventoSalud[]): void {
    const hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    this.proximos.set(
      eventos
        .filter((e) => e.fecha >= hoy || e.vencido === true)
        .sort((a, b) => a.fecha.getTime() - b.fecha.getTime()),
    );
    this.historial.set(
      eventos
        .filter((e) => e.fecha < hoy && e.vencido !== true)
        .sort((a, b) => b.fecha.getTime() - a.fecha.getTime()),
    );
  }

  private eventosDeVacunas(vacunas: Vacuna[]): EventoSalud[] {
    const eventos: EventoSalud[] = [];
    for (const v of vacunas) {
      eventos.push({
        tipo: 'vacuna',
        icono: '💉',
        titulo: `${v.nombre_vacuna} aplicada`,
        detalle:
          [
            `Dosis ${v.numero_dosis}`,
            v.veterinario_nombre ?? null,
            v.lote ? `Lote ${v.lote}` : null,
          ]
            .filter(Boolean)
            .join(' · ') || null,
        fecha: new Date(`${v.fecha_aplicacion}T00:00:00`),
      });
      if (v.fecha_proxima_dosis) {
        eventos.push({
          tipo: 'dosis',
          icono: '💉',
          titulo: `${v.nombre_vacuna} · próxima dosis`,
          detalle: `Dosis ${v.numero_dosis + 1}`,
          fecha: new Date(`${v.fecha_proxima_dosis}T00:00:00`),
        });
      }
    }
    return eventos;
  }

  private eventosDeMedicamentos(medicamentos: Medicamento[]): EventoSalud[] {
    return medicamentos.flatMap((m) => {
      const eventos: EventoSalud[] = [
        {
          tipo: 'medicamento',
          icono: '💊',
          titulo: m.nombre_medicamento,
          detalle:
            [m.dosis ? `Dosis: ${m.dosis}` : null, m.frecuencia_administracion ?? null]
              .filter(Boolean)
              .join(' · ') || null,
          fecha: new Date(`${m.fecha_inicio}T00:00:00`),
        },
      ];
      if (m.fecha_fin) {
        eventos.push({
          tipo: 'fin-medicamento',
          icono: '🏁',
          titulo: `${m.nombre_medicamento} · fin del tratamiento`,
          detalle: null,
          fecha: new Date(`${m.fecha_fin}T00:00:00`),
        });
      }
      return eventos;
    });
  }

  private eventosDeRecordatorios(recordatorios: Recordatorio[]): EventoSalud[] {
    const hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    return recordatorios.map((r) => {
      const fecha = new Date(r.fecha_programada);
      return {
        tipo: 'recordatorio' as const,
        icono: '⏰',
        titulo: r.titulo,
        detalle: r.descripcion ?? null,
        fecha,
        vencido: fecha < hoy,
      };
    });
  }

  /** punto de color: rojo vencido, verde lo proximo, gris el historial. */
  colorPunto(evento: EventoSalud): string {
    if (evento.vencido) return 'bg-rose-500';
    if (evento.fecha < new Date()) return 'bg-slate-400';
    return 'bg-emerald-500';
  }

  claseFecha(evento: EventoSalud): string {
    return evento.vencido ? 'font-medium text-rose-600' : 'text-slate-500';
  }

  /** "12 nov 2026" y, si la fecha trae hora, "12 nov 2026, 09:00". */
  fechaLegible(fecha: Date): string {
    const dia = fecha.toLocaleDateString('es', { day: 'numeric', month: 'short', year: 'numeric' });
    if (fecha.getHours() || fecha.getMinutes()) {
      return `${dia}, ${fecha.toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' })}`;
    }
    return dia;
  }
}
