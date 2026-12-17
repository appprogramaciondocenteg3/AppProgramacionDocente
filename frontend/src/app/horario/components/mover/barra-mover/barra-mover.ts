import { Component, inject } from '@angular/core';
import { nombreBloque } from '../../../../shared/utils/bloques';
import { CambiosService } from '../../../services/cambios.service';
import { MoverService } from '../../../services/mover.service';

/** Lo que va sobre la semana en el modo mover: qué se mueve, qué se está calculando y cómo salir. */
@Component({
  selector: 'app-barra-mover',
  templateUrl: './barra-mover.html',
  styleUrl: './barra-mover.css',
})
export class BarraMover {
  protected readonly mover = inject(MoverService);
  protected readonly cambios = inject(CambiosService);
  protected readonly nombreBloque = nombreBloque;
}
