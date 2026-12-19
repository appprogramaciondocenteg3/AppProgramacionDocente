import { Component, computed, inject } from '@angular/core';
import { nombreActividad } from '../../../../shared/utils/bloques';
import { AgregarService } from '../../../services/agregar.service';
import { CambiosService } from '../../../services/cambios.service';

/** Lo que va sobre la semana en el modo Asignar: qué se agrega, qué se calcula y cómo salir. */
@Component({
  selector: 'app-barra-agregar',
  templateUrl: './barra-agregar.html',
  styleUrl: './barra-agregar.css',
})
export class BarraAgregar {
  protected readonly agregar = inject(AgregarService);
  protected readonly cambios = inject(CambiosService);
  protected readonly actividad = computed(() =>
    nombreActividad(this.agregar.actividad()).toLowerCase(),
  );
}
