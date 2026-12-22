import { Component, inject } from '@angular/core';
import { MoverService } from '../../services/mover.service';
import { objetivos, Objetivo } from '../../utils/objetivos';

@Component({
  selector: 'app-objetivo',
  templateUrl: './objetivo.html',
  styleUrl: './objetivo.css',
})
export class SelectorObjetivo {
  protected mover = inject(MoverService);
  protected opciones = objetivos;
  protected claves = Object.keys(objetivos) as Objetivo[];
  protected elegir(valor: string) {
    this.mover.objetivo.set(valor as Objetivo);
  }
}
