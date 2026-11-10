import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { Chat } from './chat';

describe('Chat - apertura de la conversacion', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('en ngOnInit dispara contacto y mensajes (regresion NG0953)', async () => {
    const caja = TestBed.createComponent(Chat);
    caja.componentRef.setInput('idCita', 1);
    caja.detectChanges(); // corre ngOnInit

    // El chat debe pedir el contacto de la cita: antes del fix esto no
    // pasaba (leia el input.required en el constructor y moria en el catch).
    const reqContacto = http.expectOne('/citas-veterinarias/1/contacto');
    reqContacto.flush({
      id_cita: 1,
      id_usuario_cliente: 5,
      id_usuario_profesional: 2,
      id_profesional: 1,
      id_veterinaria: 1,
    });

    // la continuacion del await emite el pedido del hilo: espera un tick.
    await new Promise((r) => setTimeout(r));
    const reqHilo = http.expectOne('/mensajes/cita/1');
    reqHilo.flush([
      {
        id_mensaje: 9,
        id_usuario_remitente: 2,
        id_usuario_destinatario: 5,
        id_veterinaria: null,
        id_cita: 1,
        contenido: 'Hola!',
        leido: false,
        fecha_envio: '2026-11-10T23:40:00',
      },
    ]);

    // la continuacion del await llena el hilo: espera un tick mas.
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();
    expect(caja.componentInstance.hilo().length).toBe(1);
    expect(caja.componentInstance.error()).toBeNull();
  });
});
