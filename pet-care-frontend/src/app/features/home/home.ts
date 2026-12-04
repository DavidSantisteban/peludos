import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { SaludService } from '../salud/salud.service';
import { CitasService } from '../citas/citas.service';
import { MascotasService } from '../mascotas/mascota.service';
import { ReferenciasService } from '../../core/referencias.service';
import { Recordatorio } from '../salud/salud.models';
import { Cita } from '../citas/cita.models';
import { AppIcon } from '../../shared/icon/icon';

/** Recordatorio listo para la vista: nombre de mascota resuelto,
 * fecha como Date y urgencia calculada. */
interface RecordatorioVista {
  recordatorio: Recordatorio;
  nombreMascota: string;
  urgencia: 'vencido' | 'esta-semana' | 'luego';
  fecha: Date;
}

/** La cita futura mas cercana, lista para la vista. */
interface CitaProximaVista {
  id: number;
  fecha: Date;
  motivo: string;
  nombreMascota: string;
  nombreProfesional: string;
  nombreVeterinaria: string;
}

@Component({
  selector: 'app-home',
  imports: [RouterLink, AppIcon],
  templateUrl: './home.html',
  styleUrl: './home.css',
})
export class Home implements OnInit {
  auth = inject(AuthService);
  private saludService = inject(SaludService);
  private citasService = inject(CitasService);
  private mascotasService = inject(MascotasService);
  refs = inject(ReferenciasService);

  /** primeros 5 recordatorios de las mascotas del cliente (solo rol cliente). */
  recordatorios = signal<RecordatorioVista[]>([]);
  /** true cuando la carga termina (o falla): evita el parpadeo del estado vacio. */
  recordatoriosCargados = signal(false);

  /** la cita futura mas cercana del cliente (solo rol cliente). */
  citaProxima = signal<CitaProximaVista | null>(null);
  citaCargada = signal(false);

  /** nombres de mascotas compartidos entre bloques: una sola peticion. */
  private nombres?: Promise<Map<number, string>>;

  ngOnInit(): void {
    if (this.auth.usuario()?.rol !== 'cliente') return;
    void this.cargarRecordatorios();
    void this.cargarProximaCita();
  }

  private nombresDeMascotas(): Promise<Map<number, string>> {
    this.nombres ??= this.mascotasService
      .listar()
      .then((mascotas) => new Map(mascotas.map((m) => [m.id_mascota, m.nombre])));
    return this.nombres;
  }

  private async cargarRecordatorios(): Promise<void> {
    try {
      // el recordatorio solo trae id_mascota: resolvemos nombres en paralelo
      const [recordatorios, nombres] = await Promise.all([
        this.saludService.recordatorios(),
        this.nombresDeMascotas(),
      ]);
      this.recordatorios.set(this.prepararVista(recordatorios, nombres));
    } catch {
      // el bloque es un extra: si la API falla, el home sigue funcionando
      this.recordatorios.set([]);
    } finally {
      this.recordatoriosCargados.set(true);
    }
  }

  private async cargarProximaCita(): Promise<void> {
    try {
      const [citas, nombres] = await Promise.all([
        this.citasService.listar(),
        this.nombresDeMascotas(),
        this.refs.asegurar(), // nombres de profesionales y veterinarias
      ]);
      this.citaProxima.set(this.elegirProximaCita(citas, nombres));
    } catch {
      this.citaProxima.set(null);
    } finally {
      this.citaCargada.set(true);
    }
  }

  /** primera cita programada o confirmada con fecha futura. */
  private elegirProximaCita(
    citas: Cita[],
    nombres: Map<number, string>,
  ): CitaProximaVista | null {
    const ahora = new Date();
    const futura = citas
      .filter(
        (c) =>
          (c.estado === 'programada' || c.estado === 'confirmada') &&
          new Date(c.fecha_cita) >= ahora,
      )
      .sort((a, b) => new Date(a.fecha_cita).getTime() - new Date(b.fecha_cita).getTime())[0];
    if (!futura) return null;
    return {
      id: futura.id_cita,
      fecha: new Date(futura.fecha_cita),
      motivo: futura.motivo,
      nombreMascota: nombres.get(futura.id_mascota) ?? `Mascota #${futura.id_mascota}`,
      nombreProfesional: this.refs.nombreProfesional(futura.id_profesional),
      nombreVeterinaria: this.refs.nombreVeterinaria(futura.id_veterinaria),
    };
  }

  /** ordena por fecha, marca urgencia y limita a 5. */
  private prepararVista(
    recordatorios: Recordatorio[],
    nombres: Map<number, string>,
  ): RecordatorioVista[] {
    const hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    const finDeSemana = new Date(hoy);
    finDeSemana.setDate(finDeSemana.getDate() + 7);

    return recordatorios
      .filter((r) => !r.notificado)
      .map((recordatorio) => ({ recordatorio, fecha: new Date(recordatorio.fecha_programada) }))
      .filter(({ fecha }) => !Number.isNaN(fecha.getTime()))
      .map(({ recordatorio, fecha }) => {
        const urgencia: RecordatorioVista['urgencia'] =
          fecha < hoy ? 'vencido' : fecha <= finDeSemana ? 'esta-semana' : 'luego';
        return {
          recordatorio,
          fecha,
          urgencia,
          nombreMascota: nombres.get(recordatorio.id_mascota) ?? `Mascota #${recordatorio.id_mascota}`,
        };
      })
      .sort((a, b) => a.fecha.getTime() - b.fecha.getTime())
      .slice(0, 5);
  }

  /** badge de color por urgencia. */
  claseUrgencia(urgencia: RecordatorioVista['urgencia']): string {
    if (urgencia === 'vencido') return 'bg-rose-100 text-rose-800';
    if (urgencia === 'esta-semana') return 'bg-tag-100 text-tag-700';
    return 'bg-surface-soft text-ink-600';
  }

  etiquetaUrgencia(urgencia: RecordatorioVista['urgencia']): string {
    if (urgencia === 'vencido') return 'Vencido';
    if (urgencia === 'esta-semana') return 'Esta semana';
    return 'Próximamente';
  }

  /** "5 nov", con año si cambia. */
  fechaCorta(fecha: Date): string {
    const mismoAno = fecha.getFullYear() === new Date().getFullYear();
    return fecha.toLocaleDateString(
      'es',
      mismoAno ? { day: 'numeric', month: 'short' } : { day: 'numeric', month: 'short', year: 'numeric' },
    );
  }

  /** "mié 18 nov, 15:00" para la cita. */
  fechaLarga(fecha: Date): string {
    const dia = fecha.toLocaleDateString('es', { weekday: 'short', day: 'numeric', month: 'short' });
    const hora = fecha.toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' });
    return `${dia}, ${hora}`;
  }
}
