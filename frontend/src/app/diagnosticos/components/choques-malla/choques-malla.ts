import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input, model, output } from '@angular/core';
import {
  Catalogo,
  ChoqueMallaAlumnos,
  ChoqueMallaTodos,
} from '../../../escenario/interfaces/escenario';
import { nombreBloque } from '../../../shared/utils/bloques';
import { Consulta } from '../../interfaces/consulta';
import { trozos } from '../../../shared/utils/trozos';
import { asignaturaDe } from '../../utils/diagnosticos';
import { EnlaceClase } from '../../../shared/components/enlace-clase/enlace-clase';

/** La clave de un choque de malla en `alumnos`. */
export const clavePar = (x: { a: string; b: string }) => `${x.a}|${x.b}`;

/**
 * Asignaturas del mismo semestre y carrera en el mismo bloque, de todo el horario (R-DIA-02). Las
 * que no tienen alternativa van primero. Con la predicción, cada una puede pedir qué hace la
 * simulación con quienes llevan las dos.
 * Origen: PF_App.html › htmlChoquesDeMalla y textoChoqueMalla
 */
@Component({
  selector: 'app-choques-malla',
  imports: [EnlaceClase, NgTemplateOutlet],
  templateUrl: './choques-malla.html',
  styleUrls: ['../seccion.css', './choques-malla.css'],
})
export class ChoquesMalla {
  readonly escenario = input.required<string>();
  readonly catalogo = input.required<Catalogo>();
  readonly malla = input.required<ChoqueMallaTodos[]>();
  /** Las carreras que se pueden elegir para filtrar. */
  readonly carreras = input.required<string[]>();
  /** Las elegidas: sin ninguna, todas. */
  readonly elegidas = model<string[]>([]);
  /** El filtro de carreras se está pidiendo. */
  readonly actualizando = input(false);
  readonly conPrediccion = input(false);
  /** Lo que se pidió de cada par, por `clavePar`. */
  readonly alumnos = input<Record<string, Consulta<ChoqueMallaAlumnos>>>({});
  readonly verAlumnos = output<{ a: string; b: string }>();

  protected readonly graves = computed(() => this.malla().filter((x) => x.sinAlternativa));
  protected readonly leves = computed(() => this.malla().filter((x) => !x.sinAlternativa));
  protected readonly nombreBloque = nombreBloque;
  protected readonly trozos = trozos;
  protected readonly clave = clavePar;

  /** La asignatura que tiene un solo paralelo, de las dos del par. */
  protected unico(x: ChoqueMallaTodos): string {
    const cat = this.catalogo();
    const a = asignaturaDe(cat, x.a);
    return (cat.cursoParalelos[a]?.length ?? 0) === 1 ? a : asignaturaDe(cat, x.b);
  }

  protected alternar(carrera: string): void {
    this.elegidas.update((l) =>
      l.includes(carrera) ? l.filter((c) => c !== carrera) : [...l, carrera],
    );
  }
}
