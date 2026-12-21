import {
  Component,
  ElementRef,
  computed,
  inject,
  input,
  model,
  signal,
  viewChild,
} from '@angular/core';
import { tono } from '../../../shared/utils/tono';
import { Escenario } from '../../../escenario/interfaces/escenario';
import {
  Filtros,
  SIN_CARRERA,
  Tipo,
  alternar,
  aplicarFiltros,
  buscarProfesores,
  carrerasDe,
  carrerasDisponibles,
  compararSemestres,
  grupoTipo,
  marcarNinguna,
  marcarTipo,
  marcarTodas,
  pasaCarreraYTipo,
  profesoresConClases,
  semestresDisponibles,
} from '../../utils/filtros';

const PESTANAS = ['Asignaturas', 'Profesores', 'Salas'] as const;
export type Pestana = (typeof PESTANAS)[number];
const TIPOS: { tipo: Tipo; nombre: string }[] = [
  { tipo: 'PROPIA', nombre: 'Propias' },
  { tipo: 'PRESTACION', nombre: 'Prestación' },
  { tipo: 'OTRAS', nombre: 'A otras escuelas' },
];

/**
 * La lista para elegir qué se ve en la semana (R-UI-02). Los textos vienen del archivo importado:
 * van siempre interpolados.
 *
 * Origen: PF_App.html › pintarLateral y marcarTipoProfesores (faltan los paralelos sin horario, 16e, y la tabla, 16g)
 */
@Component({
  selector: 'app-lista-lateral',
  templateUrl: './lista-lateral.html',
  styleUrl: './lista-lateral.css',
})
export class ListaLateral {
  readonly escenario = input.required<Escenario>();
  readonly filtros = model.required<Filtros>();

  protected readonly pestanas = PESTANAS;
  /** La pestaña abierta. La página la cambia para «Ver en la semana» desde el detalle. */
  readonly pestana = model<Pestana>('Asignaturas');
  protected readonly buscar = signal('');
  private readonly cajaBuscar = viewChild<ElementRef<HTMLElement>>('cajaBuscar');
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  protected readonly semestres = computed(() => semestresDisponibles(this.escenario()));
  protected readonly carreras = computed(() =>
    carrerasDisponibles(this.escenario()).map((carrera) => ({
      carrera,
      nombre: carrera === SIN_CARRERA ? 'Sin carrera' : carrera,
    })),
  );
  /** Como en la app antigua, «A otras escuelas» solo aparece si hay alguna. */
  protected readonly tipos = computed(() => {
    const hayOtras = this.escenario().asignaturas.some((a) => grupoTipo(a) === 'OTRAS');
    return TIPOS.filter((t) => t.tipo !== 'OTRAS' || hayOtras);
  });

  /** Por semestre, las de las carreras y los tipos marcados; una marcada a mano no desaparece. */
  protected readonly grupos = computed(() => {
    const filtros = this.filtros();
    const buscado = this.buscar().trim().toLowerCase();
    const { asignaturas, catalogo } = this.escenario();
    const paralelos = new Map(Object.entries(catalogo.cursoParalelos));
    const grupos = new Map<string, { sigla: string; nombre: string; datos: string }[]>();
    for (const a of asignaturas) {
      if (!pasaCarreraYTipo(a, filtros) && !filtros.asignaturas.has(a.asignatura)) continue;
      if (!`${a.asignatura} ${a.nombre}`.toLowerCase().includes(buscado)) continue;
      const n = paralelos.get(a.asignatura)?.length ?? 0;
      const grupo = grupos.get(a.semestre) ?? [];
      grupo.push({
        sigla: a.asignatura,
        nombre: a.nombre,
        datos: [
          n ? `${n} ${n === 1 ? 'paralelo' : 'paralelos'}` : 'sin clases en el horario',
          carrerasDe(a).join(', '),
        ].join(' · '),
      });
      grupos.set(a.semestre, grupo);
    }
    return [...grupos]
      .sort(([a], [b]) => compararSemestres(a, b))
      .map(([semestre, lista]) => ({
        titulo: semestre ? `Semestre ${semestre}` : 'Sin semestre',
        asignaturas: lista,
      }));
  });

  protected readonly profesores = computed(() => profesoresConClases(this.escenario()));
  protected readonly buscarProfesor = signal('');
  protected readonly profesoresVisibles = computed(() =>
    buscarProfesores(this.profesores(), this.buscarProfesor(), this.filtros().profesores),
  );
  protected readonly nPlanta = computed(
    () => this.profesores().filter((p) => p.tipo === 'PLANTA').length,
  );
  protected readonly nAgregados = computed(
    () => this.profesores().filter((p) => p.tipo === 'AGREGADO').length,
  );

  protected readonly nA3 = computed(
    () => this.escenario().catalogo.entradas.filter((e) => e.pideA3).length,
  );
  /**
   * Las salas con sus clases. Se omite la que solo tiene réplicas: va con su sala real. La API no
   * dice cuáles son Génesis (pedido 1 de specs/interfaz-lista-detalle).
   */
  protected readonly salas = computed(() => {
    const { salas, catalogo } = this.escenario();
    const todas = salas.map((s) => {
      const entradas = catalogo.entradas.filter((e) => e.columna === s.columna - 1);
      return {
        columna: s.columna - 1,
        nombre: s.nombreVisible,
        pool: s.pool,
        capacidad: s.capacidad,
        clases: entradas.filter((e) => !e.replica).length,
        soloReplicas: entradas.length > 0 && entradas.every((e) => e.replica),
      };
    });
    const visibles = todas.filter((s) => !s.soloReplicas);
    return [
      { titulo: 'Salas', salas: visibles.filter((s) => !s.pool) },
      { titulo: 'Salas que se piden', salas: visibles.filter((s) => s.pool) },
    ].filter((g) => g.salas.length);
  });

  protected readonly tono = tono;

  /**
   * Lleva el foco a la casilla de ese profesor (por `nombreComparable`), en la pestaña Profesores. Un
   * marcado se ve aunque la búsqueda no lo nombre (`buscarProfesores`). Para «Ver a NOMBRE en la
   * semana» con la lista plegada.
   */
  enfocarProfesor(clave: string): void {
    const casilla = [
      ...this.host.nativeElement.querySelectorAll<HTMLInputElement>('input[data-profesor]'),
    ].find((x) => x.dataset['profesor'] === clave);
    casilla?.focus();
    casilla?.scrollIntoView?.({ block: 'center' }); // jsdom no lo tiene
  }

  protected alternarFiltro(grupo: 'semestres' | 'carreras' | 'tipos', valor: string): void {
    const filtros = this.filtros();
    const otro = { ...filtros, [grupo]: alternar<string>(filtros[grupo], valor) };
    this.filtros.set(aplicarFiltros(this.escenario().asignaturas, otro));
  }

  protected alternarAsignatura(sigla: string): void {
    const filtros = this.filtros();
    const asignatura = this.escenario().asignaturas.find((a) => a.asignatura === sigla)!;
    // Si no pasa la carrera o el tipo, al desmarcarla sale de la lista: que no se pierda el foco.
    if (filtros.asignaturas.has(sigla) && !pasaCarreraYTipo(asignatura, filtros)) {
      this.cajaBuscar()?.nativeElement.focus();
    }
    this.alternarMarca('asignaturas', sigla);
  }

  protected alternarMarca(grupo: 'asignaturas' | 'profesores' | 'salas', valor: string | number) {
    this.filtros.update((f) => ({ ...f, [grupo]: alternar<string | number>(f[grupo], valor) }));
  }

  /** «Marcar planta» y «Marcar agregados»: suman a lo marcado. */
  protected marcarTipo(tipo: 'PLANTA' | 'AGREGADO'): void {
    if (!(tipo === 'PLANTA' ? this.nPlanta() : this.nAgregados())) return;
    this.filtros.update((f) => marcarTipo(f, this.profesores(), tipo));
  }

  protected desmarcar(grupo: 'profesores' | 'salas'): void {
    this.filtros.update((f) => ({ ...f, [grupo]: new Set() }));
  }

  protected todas(): void {
    this.filtros.update((f) => marcarTodas(this.escenario().asignaturas, f));
  }

  protected ninguna(): void {
    this.filtros.update(marcarNinguna);
  }
}
