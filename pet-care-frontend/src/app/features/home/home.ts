import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { SaludService } from '../salud/salud.service';
import { MascotasService } from '../mascotas/mascota.service';
import { Recordatorio } from '../salud/salud.models';

/** Recordatorio listo para la vista: nombre de mascota resuelto,
 * fecha como Date y urgencia calculada. */
interface RecordatorioVista {
  recordatorio: Recordatorio;
  nombreMascota: string;
  urgencia: 'vencido' | 'esta-semana' | 'luego';
  fecha: Date;
}

@Component({
  selector: 'app-home',
  imports: [RouterLink],
  templateUrl: './home.html',
  styleUrl: './home.css',
})
export class Home implements OnInit {
  auth = inject(AuthService);
  private saludService = inject(SaludService);
  private mascotasService = inject(MascotasService);

  /** primeros 5 recordatorios de las mascotas del cliente (solo rol cliente). */
  recordatorios = signal<RecordatorioVista[]>([]);
  /** true cuando la carga termina (o falla): evita el parpadeo del estado vacio. */
  recordatoriosCargados = signal(false);

  ngOnInit(): void {
    if (this.auth.usuario()?.rol !== 'cliente') return;
    void this.cargarRecordatorios();
  }

  private async cargarRecordatorios(): Promise<void> {
    try {
      // el recordatorio solo trae id_mascota: resolvemos nombres en paralelo
      const [recordatorios, mascotas] = await Promise.all([
        this.saludService.recordatorios(),
        this.mascotasService.listar(),
      ]);
      this.recordatorios.set(this.prepararVista(recordatorios, mascotas));
    } catch {
      // el bloque es un extra: si la API falla, el home sigue funcionando
      this.recordatorios.set([]);
    } finally {
      this.recordatoriosCargados.set(true);
    }
  }

  /** ordena por fecha, marca urgencia y limita a 5. */
  private prepararVista(
    recordatorios: Recordatorio[],
    mascotas: { id_mascota: number; nombre: string }[],
  ): RecordatorioVista[] {
    const nombres = new Map(mascotas.map((m) => [m.id_mascota, m.nombre]));
    const hoy = new Date();
    hoy.setHours(0, 0, 0, 0);
    const finDeSemana = new Date(hoy);
    finDeSemana.setDate(finDeSemana.getDate() + 7);

    return recordatorios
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

  /** badge de color por urgencia (Tailwind). */
  claseUrgencia(urgencia: RecordatorioVista['urgencia']): string {
    if (urgencia === 'vencido') return 'bg-rose-100 text-rose-700';
    if (urgencia === 'esta-semana') return 'bg-amber-100 text-amber-700';
    return 'bg-slate-100 text-slate-500';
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
}
