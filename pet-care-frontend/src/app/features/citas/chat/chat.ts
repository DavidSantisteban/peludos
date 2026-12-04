import { Component, DestroyRef, OnInit, computed, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CitasService } from '../citas.service';
import { Mensaje } from '../cita.models';
import { AuthService } from '../../../core/auth.service';
import { mensajeDeError } from '../../../core/api-error';
import { AppIcon } from '../../../shared/icon/icon';

/** Chat de una cita: carga la conversacion, la refresca cada 4 s mientras
 * esta montado, y marca como leidos los mensajes recibidos. Reusable por
 * el cliente (F2) y el profesional (paso 6). */
@Component({
  selector: 'app-chat',
  imports: [FormsModule, AppIcon],
  templateUrl: './chat.html',
  styleUrl: './chat.css',
})
export class Chat implements OnInit {
  private citasService = inject(CitasService);
  private auth = inject(AuthService);
  private destroyRef = inject(DestroyRef);

  /** Cita de la que se muestra el chat. */
  idCita = input.required<number>();

  hilo = signal<Mensaje[]>([]);
  cargando = signal(true);
  error = signal<string | null>(null);
  enviando = signal(false);
  sinContraparte = signal(false);
  borrador = '';

  private miId = 0;
  private contraparteId = 0;
  private intervalo?: ReturnType<typeof setInterval>;

  /** mensajes propios al pie, los de la contraparte arriba de la ventana. */
  ordenado = computed(() => [...this.hilo()].sort((a, b) => a.fecha_envio.localeCompare(b.fecha_envio)));

  constructor() {
    // miId se lee aqui: usuario() ya esta cargado cuando el chat se monta
    // dentro de una pagina con sesion activa.
    this.miId = this.auth.usuario()?.id_usuario ?? 0;
  }

  /** En ngOnInit, no en el constructor: idCita es input.required y leerlo
   *  en el constructor lanza NG0953 (los inputs se escriben despues de
   *  construir el componente). Era la causa del 'No se pudo abrir el chat'.
   */
  ngOnInit(): void {
    void this.iniciar().then(() => {
      this.intervalo = setInterval(() => void this.refrescar(), 4000);
      this.destroyRef.onDestroy(() => {
        if (this.intervalo) clearInterval(this.intervalo);
      });
    });
  }

  private async iniciar(): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      const contacto = await this.citasService.contactoDe(this.idCita());
      // contraparte: el otro participante de la cita.
      const soyCliente = contacto.id_usuario_cliente === this.miId;
      this.contraparteId = (soyCliente ? contacto.id_usuario_profesional : contacto.id_usuario_cliente) ?? 0;
      if (this.contraparteId === 0) {
        this.sinContraparte.set(true);
        this.cargando.set(false);
        return;
      }
      await this.refrescar();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo abrir el chat'));
    } finally {
      this.cargando.set(false);
    }
  }

  private async refrescar(): Promise<void> {
    if (!this.contraparteId) return;
    try {
      const mensajes = await this.citasService.conversacionDeCita(this.idCita());
      const previos = this.hilo().length;
      // marcar leídos los recibidos sin leer (el badge del menu baja).
      const noLeidos = mensajes.filter((m) => m.id_usuario_remitente === this.contraparteId && !m.leido);
      await Promise.all(noLeidos.map((m) => this.citasService.marcarLeido(m.id_mensaje)));
      this.hilo.set(mensajes.map((m) => (m.id_usuario_remitente === this.contraparteId ? { ...m, leido: true } : m)));
      if (mensajes.length > previos) {
        setTimeout(() => this.scrollAbajo()); // uno mal frames para el DOM
      }
    } catch {
      // polling silencioso: si falla un ciclo (p. ej. red), lo reintenta el proximo tick
    }
  }

  async enviar(ev?: Event): Promise<void> {
    ev?.preventDefault();
    const texto = this.borrador.trim();
    if (!texto || this.enviando() || !this.contraparteId) return;
    this.enviando.set(true);
    this.error.set(null);
    try {
      await this.citasService.enviar(this.contraparteId, this.idCita(), texto);
      this.borrador = '';
      await this.refrescar();
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo enviar el mensaje'));
    } finally {
      this.enviando.set(false);
    }
  }

  private scrollAbajo(): void {
    const caja = document.getElementById('chat-scroll');
    if (caja) caja.scrollTop = caja.scrollHeight;
  }
}
