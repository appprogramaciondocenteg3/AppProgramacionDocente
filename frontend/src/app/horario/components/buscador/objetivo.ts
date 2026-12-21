import { Component, inject } from '@angular/core';
import { MoverService } from '../../services/mover.service';
import { objetivos, Objetivo } from '../../utils/objetivos';

@Component({
  selector: 'app-objetivo',
  template: ` <label
    >¿Qué quieres mejorar?
    <select #campo [value]="mover.objetivo()" (change)="elegir(campo.value)">
      @for (k of claves; track k) {
        <option [value]="k" [selected]="mover.objetivo() === k">{{ opciones[k] }}</option>
      }
    </select></label
  >`,
  styles: `
    label {
      display: block;
      font-weight: 600;
      margin: 12px 0 8px;
    }
    select {
      display: block;
      width: 100%;
      padding: 9px 6px;
      border: 1px solid var(--verde2);
      border-radius: 7px;
      margin-top: 5px;
      background: white;
      color: var(--cabecera);
      font: inherit;
    }
  `,
})
export class SelectorObjetivo {
  protected mover = inject(MoverService);
  protected opciones = objetivos;
  protected claves = Object.keys(objetivos) as Objetivo[];
  protected elegir(valor: string) {
    this.mover.objetivo.set(valor as Objetivo);
  }
}
