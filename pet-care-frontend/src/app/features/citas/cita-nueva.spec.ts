import { TestBed, ComponentFixture } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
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
