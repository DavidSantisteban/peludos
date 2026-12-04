import { TestBed, ComponentFixture } from '@angular/core/testing';
import { Component } from '@angular/core';
import { provideRouter } from '@angular/router';
import { vi } from 'vitest';
import { CitaNueva } from './cita-nueva';
import { CitasService } from './citas.service';
import { ProfesionalPublico } from './cita.models';

const PROFESIONALES: ProfesionalPublico[] = [
  {
    id_profesional: 1,
    id_veterinaria: 1,
    nombre_completo: 'Ana Veterinaria',
    especialidad: 'Medicina General',
  },
  {
    id_profesional: 9,
    id_veterinaria: 2,
    nombre_completo: 'Otra Vet',
    especialidad: 'Cirugia',
  },
];

describe('CitaNueva - desplegable de profesionales', () => {
  let comp: CitaNueva;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [CitaNueva],
      providers: [
        provideRouter([]),
        {
          provide: CitasService,
          useValue: {
            mascotas: () => Promise.resolve([]),
            veterinarias: () => Promise.resolve([]),
            profesionales: () => Promise.resolve(PROFESIONALES),
            crear: () => Promise.resolve({}),
          },
        },
      ],
    }).compileComponents();
    const caja: ComponentFixture<CitaNueva> = TestBed.createComponent(CitaNueva);
    comp = caja.componentInstance;
    // deja correr el ngOnInit -> cargar() con los stubs
    await caja.whenStable();
  });

  it('antes de elegir veterinaria la lista esta vacia', () => {
    expect(comp.proDeVet().length).toBe(0);
  });

  it('al elegir una veterinaria repuebla con sus profesionales (regresion)', () => {
    comp.vetCambiada('1');
    expect(comp.proDeVet().map((p) => p.id_profesional)).toEqual([1]);
  });

  it('al cambiar a otra veterinaria la lista cambia y limpia el profesional', () => {
    comp.vetCambiada('1');
    comp.vetCambiada('2');
    expect(comp.proDeVet().map((p) => p.id_profesional)).toEqual([9]);
    expect(comp.form.controls.id_profesional.value).toBe('');
  });
});

/** destino minimo para que navigate(['/citas']) no rechace el promise. */
@Component({ template: '' })
class Destino {}

describe('CitaNueva - boton de pedir cita', () => {
  let comp: CitaNueva;
  let caja: ComponentFixture<CitaNueva>;
  let crearSpy: ReturnType<typeof vi.fn>;

  function montar(): void {
    crearSpy = vi.fn().mockResolvedValue({});
    TestBed.configureTestingModule({
      imports: [CitaNueva],
      providers: [
        provideRouter([{ path: 'citas', component: Destino }]),
        {
          provide: CitasService,
          useValue: {
            mascotas: () => Promise.resolve([{ id_mascota: 7, nombre: 'Firulais', especie: 'perro' }]),
            veterinarias: () => Promise.resolve([{ id_veterinaria: 1, nombre_comercial: 'Vet Central', direccion: 'Av 1' }]),
            profesionales: () => Promise.resolve(PROFESIONALES),
            crear: crearSpy,
          },
        },
      ],
    });
    caja = TestBed.createComponent(CitaNueva);
    comp = caja.componentInstance;
  }

  async function cargado(): Promise<void> {
    await caja.whenStable();
    caja.detectChanges();
  }

  function botonEnviar(): HTMLButtonElement {
    return Array.from((caja.nativeElement as HTMLElement).querySelectorAll('button')).find(
      (b) => b.textContent?.trim() === 'Pedir cita',
    ) as HTMLButtonElement;
  }

  it('con el formulario completo el click dispara la creacion de la cita', async () => {
    montar();
    await cargado();
    // el usuario opera por el DOM: los selects disparan (change), que es lo
    // que repuebla el listado de profesionales y copia la vet al signal
    const vetSelect = (caja.nativeElement as HTMLElement).querySelector('#id_veterinaria') as HTMLSelectElement;
    vetSelect.value = '1';
    vetSelect.dispatchEvent(new Event('change'));
    caja.detectChanges();

    const proSelect = (caja.nativeElement as HTMLElement).querySelector('#id_profesional') as HTMLSelectElement;
    proSelect.value = '1';
    proSelect.dispatchEvent(new Event('change'));
    caja.detectChanges();

    comp.form.controls.id_mascota.setValue('7');
    comp.form.controls.fecha_cita.setValue('2026-12-01T10:00');
    comp.form.controls.motivo.setValue('Control general');
    caja.detectChanges();
    expect(comp.form.valid).toBe(true);

    botonEnviar().click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(crearSpy).toHaveBeenCalledTimes(1);
    const datos = crearSpy.mock.calls[0][0];
    expect(datos.id_mascota).toBe(7);
    expect(datos.id_profesional).toBe(1);
    expect(datos.fecha_cita).toBe(new Date('2026-12-01T10:00').toISOString());
    expect(datos.fecha_cita.endsWith('Z')).toBe(true);
  });

  it('con el formulario incompleto el click muestra que revisar (no se queda callado)', async () => {
    montar();
    await cargado();
    // solo mascota: el resto falta
    comp.form.controls.id_mascota.setValue('7');
    caja.detectChanges();

    botonEnviar().click();
    await new Promise((r) => setTimeout(r));
    caja.detectChanges();

    expect(crearSpy).not.toHaveBeenCalled();
    const texto = (caja.nativeElement as HTMLElement).textContent ?? '';
    expect(texto).toContain('Revisa los campos marcados');
    // y cada campo faltante tiene su propio aviso
    expect(texto).toContain('Elegí una veterinaria');
    expect(texto).toContain('Elegí el profesional');
  });
});
