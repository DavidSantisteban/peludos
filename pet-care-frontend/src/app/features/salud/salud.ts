import { Component, OnInit, inject, signal, viewChild } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { MascotasService } from '../mascotas/mascota.service';
import { Mascota } from '../mascotas/mascota.models';
import { mensajeDeError } from '../../core/api-error';
import { VacunasSection } from './vacunas-section/vacunas-section';
import { MedicamentosSection } from './medicamentos-section/medicamentos-section';
import { RecordatoriosSection } from './recordatorios-section/recordatorios-section';
import { TimelineSalud } from './timeline-salud/timeline-salud';
import { AppIcon } from '../../shared/icon/icon';
import { IllustrationKind, PetIllustration } from '../../shared/pet-illustration/pet-illustration';

/** Ficha de salud de una mascota (3 secciones: vacunas, medicamentos, recordatorios). */
@Component({
  selector: 'app-salud',
  imports: [RouterLink, VacunasSection, MedicamentosSection, RecordatoriosSection, TimelineSalud, AppIcon, PetIllustration],
  templateUrl: './salud.html',
  styleUrl: './salud.css',
})
export class Salud implements OnInit {
  private mascotasService = inject(MascotasService);
  private route = inject(ActivatedRoute);

  idMascota = signal<number>(0);
  mascota = signal<Mascota | null>(null);
  cargando = signal(true);
  error = signal<string | null>(null);
  private timeline = viewChild(TimelineSalud);

  refrescarTimeline(): void {
    void this.timeline()?.cargar();
  }

  ilustracionDe(especie: string): IllustrationKind {
    const e = especie.trim().toLowerCase();
    if (e.includes('perro')) return 'dog';
    if (e.includes('gato')) return 'cat';
    return 'pet';
  }

  ngOnInit(): void {
    const id = Number(this.route.snapshot.paramMap.get('id'));
    this.idMascota.set(id);
    void this.cargar(id);
  }

  async cargar(id: number): Promise<void> {
    this.cargando.set(true);
    this.error.set(null);
    try {
      this.mascota.set(await this.mascotasService.obtener(id));
    } catch (err) {
      this.error.set(mensajeDeError(err, 'No se pudo cargar la mascota'));
    } finally {
      this.cargando.set(false);
    }
  }
}
