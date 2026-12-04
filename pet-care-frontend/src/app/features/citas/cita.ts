import { Component, OnInit, inject, signal } from '@angular/core';
import { ActivatedRoute, Router } from '@angular/router';
import { RouterLink } from '@angular/router';
import { CitasService } from './citas.service';
import { Cita } from './cita.models';
import { ReferenciasService } from '../../core/referencias.service';
import { mensajeDeError } from '../../core/api-error';
import { Chat } from './chat/chat';
import { AppIcon } from '../../shared/icon/icon';
import { formatearFechaLocal } from './fecha';

@Component({
  selector: 'app-cita',
  imports: [RouterLink, Chat, AppIcon],
  templateUrl: './cita.html',
  styleUrl: './cita.css',
})
export class CitaDetalle implements OnInit {
  private citasService = inject(CitasService);
  private route = inject(ActivatedRoute);
  private router = inject(Router);
  /** nombres de veterinaria/profesional para la ficha (publico al template). */
  refs = inject(ReferenciasService);

  idCita = signal(0);
  cita = signal<Cita | null>(null);
  cargando = signal(true);
  error = signal<string | null>(null);
  cancelando = signal(false);

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.idCita.set(id);
    void this.cargar();
  }

  async cargar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      void this.refs.asegurar(); // nombres para la ficha, en paralelo
      this.cita.set(await this.citasService.obtener(this.idCita()));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar la cita'));
    } finally {
      this.cargando.set(false);
    }
  }

  async cancelar(): Promise<void> {
    if (!confirm('¿Cancelar esta cita? No se puede deshacer desde la app.')) return;
    this.cancelando.set(true);
    try {
      this.cita.set(await this.citasService.cancelar(this.idCita()));
    } catch (err) {
      alert(mensajeDeError(err, 'No se pudo cancelar la cita'));
    } finally {
      this.cancelando.set(false);
    }
  }

  volverAlListado(): void {
    void this.router.navigate(['/citas']);
  }

  /** badge visual por estado (igual que el listado). */
  badge(estado: string): { clase: string; label: string } {
    const map: Record<string, { clase: string; label: string }> = {
      programada: { clase: 'bg-tag-100 text-tag-700', label: 'Programada' },
      confirmada: { clase: 'bg-pine-100 text-pine-900', label: 'Confirmada' },
      completada: { clase: 'bg-sky-100 text-sky-800', label: 'Completada' },
      cancelada: { clase: 'bg-surface-soft text-ink-600', label: 'Cancelada' },
    };
    return map[estado] ?? { clase: 'bg-surface-soft text-ink-600', label: estado };
  }

  fechaVisible(iso: string): string {
    return formatearFechaLocal(iso);
  }
}
