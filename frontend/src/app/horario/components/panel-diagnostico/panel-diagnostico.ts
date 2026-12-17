import { Component, ElementRef, computed, input, output, viewChild } from '@angular/core';
import { Choques, Diagnosticos, Entrada, Escenario } from '../../../escenario/interfaces/escenario';
import { RouterLink } from '@angular/router';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { Carga } from '../../services/panel.service';
import { nombreActividad, nombreBloque } from '../../../shared/utils/bloques';

/** Los pares que trae el resumen de la API, como máximo. */
const TOPE_PARES = 10;

/**
 * El diagnóstico de todo el escenario, aunque los filtros oculten sus clases: dónde chocan los
 * alumnos y otros controles. Los pares vienen divididos por las réplicas; los choques por bloque, en
 * alumnos simulados; el sobrecupo es matrícula de la planilla.
 *
 * Origen: PF_App.html › pintarDetalleResumen (el resto de sus secciones: 16f)
 */
@Component({
  selector: 'app-panel-diagnostico',
  imports: [CifraPipe, RouterLink],
  templateUrl: './panel-diagnostico.html',
  styleUrl: './panel-diagnostico.css',
})
export class PanelDiagnostico {
  readonly escenario = input.required<Escenario>();
  /** Los de todo el horario. */
  readonly choques = input.required<Carga<Choques>>();
  readonly diagnosticos = input.required<Carga<Diagnosticos>>();
  /** El horario guardado ya no es el que se ve: no hay respuesta que esperar. */
  readonly cambiado = input(false);
  /** Se abrió con un botón: también se cierra con uno. */
  readonly enHoja = input(false);
  /** Ir a la clase de un paralelo en un bloque o, sin él, a la primera. */
  readonly ir = output<{ paralelo: string; bloque?: number }>();
  readonly elegir = output<Entrada>();
  readonly verBloque = output<number>();
  readonly reintentar = output<void>();
  readonly cerrar = output<void>();

  protected readonly nombreBloque = nombreBloque;
  private readonly titulo = viewChild.required<ElementRef<HTMLElement>>('titulo');

  /** Vacío hasta saber, por los choques, que la predicción está al día. */
  protected readonly pares = computed(() => {
    const resumen = this.escenario().fotografia?.resumen;
    return resumen && this.choques().valor?.replicas ? resumen.choquesTop : [];
  });
  protected readonly puedeHaberMas = computed(() => this.pares().length >= TOPE_PARES);

  protected readonly bloques = computed(() => {
    const { bloques = [], replicas = null } = this.choques().valor ?? {};
    if (!replicas) return [];
    return bloques
      .filter((b) => b.alumnosConChoque)
      .map((b) => ({ bloque: b.bloque, alumnos: b.alumnosConChoque! / replicas }))
      .sort((x, y) => y.alumnos - x.alumnos || x.bloque - y.bloque);
  });

  protected readonly sinCapacidad = computed(
    () => this.escenario().salas.filter((s) => !s.capacidad).length,
  );

  protected readonly noDisponibles = computed(() =>
    (this.diagnosticos().valor?.profesores ?? []).flatMap((p) =>
      p.noDisp.flatMap((b) =>
        b.clases.map((c) => ({ profesor: p.nombre, paralelo: c.paralelo, bloque: b.id })),
      ),
    ),
  );

  protected readonly protegidas = computed(() => {
    const { catalogo, bloquesProtegidos } = this.escenario();
    return catalogo.entradas
      .filter((e) => !e.replica && bloquesProtegidos.includes(e.bloque))
      .sort((x, y) => x.bloque - y.bloque)
      .map((clase) => ({
        clase,
        actividad: nombreActividad(clase.actividad).slice(0, 3).toLowerCase(),
      }));
  });

  /** Con horas impares el total calza: no falta ninguna clase. */
  protected readonly horas = computed(() =>
    (this.diagnosticos().valor?.horas ?? []).filter((h) => h.faltan > 0 && !h.impar),
  );

  enfocar(): void {
    this.titulo().nativeElement.focus();
  }

  protected alReintentar(): void {
    this.enfocar(); // el botón desaparece
    this.reintentar.emit();
  }
}
