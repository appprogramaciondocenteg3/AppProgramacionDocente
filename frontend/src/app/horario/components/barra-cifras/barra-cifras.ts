import { Component, input } from '@angular/core';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { Fotografia } from '../../../escenario/interfaces/escenario';

/** Las cifras del semestre (R-UI-03), tal como las entrega la API: ya divididas por réplicas. */
@Component({
  selector: 'app-barra-cifras',
  imports: [CifraPipe],
  templateUrl: './barra-cifras.html',
  styleUrl: './barra-cifras.css',
})
export class BarraCifras {
  readonly fotografia = input.required<Fotografia>();
}
