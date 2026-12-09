import { computed, inject, Injectable, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

import {
  ClaseVista,
  ErrorApi,
  Evaluacion,
  Problema,
  Resumen,
  ResumenMovimiento,
  Vista,
} from '../../core/modelo/escenario';
import { fmt, signo } from '../../core/modelo/formato';
import { EscenariosPuerto } from '../../core/puertos/escenarios.puerto';

export interface Seleccion {
  paralelo: string;
  bloque: number;
  sala: string;
}

export interface Mensaje {
  tipo: 'ok' | 'error';
  texto: string;
}

/**
 * Estado de la pantalla del horario. Solo guarda lo que llega del backend y lo que la persona elige:
 * los cálculos son del motor. Modos de la semana (R-UI-01): Normal, y Mover al elegir una clase.
 */
@Injectable()
export class HorarioStore {
  private readonly api = inject(EscenariosPuerto);

  readonly vista = signal<Vista | null>(null);
  readonly informe = signal<Problema[]>([]);
  readonly resumenInicial = signal<Resumen | null>(null); // para las diferencias de R-UI-03
  readonly movimientosAplicados = signal(0);
  readonly ocupado = signal(false);
  readonly mensaje = signal<Mensaje | null>(null);

  readonly seleccion = signal<Seleccion | null>(null);
  readonly sugerencias = signal<ResumenMovimiento[]>([]);
  readonly destino = signal<number | null>(null);
  readonly evaluacion = signal<Evaluacion | null>(null);
  readonly salaElegida = signal<string | null>(null);

  readonly asignaturasVisibles = signal<ReadonlySet<string>>(new Set());

  readonly replicas = computed(() => this.vista()?.replicas ?? 1);
  readonly modo = computed(() => (this.seleccion() ? 'mover' : 'normal'));

  /** Asignatura → semestre (null si no viene en la tabla de asignaturas). */
  readonly semestres = computed(() => {
    const v = this.vista();
    const porClave = new Map((v?.asignaturas ?? []).map((a) => [a.clave, a.semestre]));
    const resultado = new Map<string, number | null>();
    for (const p of v?.paralelos ?? []) resultado.set(p.asignatura, porClave.get(p.asignatura) ?? null);
    return resultado;
  });

  readonly asignaturaDe = computed(() => new Map((this.vista()?.paralelos ?? []).map((p) => [p.paralelo, p.asignatura])));

  /** Clases visibles por bloque: sin las anotaciones de réplica y según el filtro de asignaturas. */
  readonly clasesPorBloque = computed(() => {
    const visibles = this.asignaturasVisibles();
    const asignatura = this.asignaturaDe();
    const porBloque = new Map<number, ClaseVista[]>();
    for (const c of this.vista()?.clases ?? []) {
      if (c.replica) continue;
      if (!c.excluida && !visibles.has(asignatura.get(c.paralelo) ?? '')) continue;
      const lista = porBloque.get(c.bloque) ?? [];
      lista.push(c);
      porBloque.set(c.bloque, lista);
    }
    return porBloque;
  });

  /** En modo Mover: destino → deltas y avisos (las sugerencias traen los 35 destinos posibles). */
  readonly sugerenciaPorDestino = computed(() => new Map(this.sugerencias().map((s) => [s.idHasta, s])));

  readonly paraleloElegido = computed(() => {
    const s = this.seleccion();
    return s ? (this.vista()?.paralelos.find((p) => p.paralelo === s.paralelo) ?? null) : null;
  });

  async importar(archivos: File[], replicas: number): Promise<void> {
    await this.trabajar(async () => {
      const r = await firstValueFrom(this.api.importar(archivos, replicas));
      this.informe.set(r.informe);
      if (!r.escenarioId) {
        this.mensaje.set({ tipo: 'error', texto: 'No se creó el horario: revisa el informe.' });
        return;
      }
      const vista = await firstValueFrom(this.api.ver(r.escenarioId));
      this.cargar(vista, true);
      this.mensaje.set(null);
    });
  }

  async elegirClase(c: ClaseVista): Promise<void> {
    const actual = this.seleccion();
    if (actual && actual.paralelo === c.paralelo && actual.bloque === c.bloque) {
      this.descartar();
      return;
    }
    this.descartar();
    this.seleccion.set({ paralelo: c.paralelo, bloque: c.bloque, sala: c.sala });
    const v = this.vista();
    if (!v) return;
    await this.trabajar(async () => {
      this.sugerencias.set(await firstValueFrom(this.api.sugerencias(v.escenarioId, c.paralelo, c.bloque)));
    });
  }

  async elegirDestino(hasta: number): Promise<void> {
    const v = this.vista(), s = this.seleccion();
    if (!v || !s || hasta === s.bloque || this.paraleloElegido()?.bloques.includes(hasta)) return;
    this.destino.set(hasta);
    this.evaluacion.set(null);
    this.salaElegida.set(null);
    await this.trabajar(async () => {
      const ev = await firstValueFrom(this.api.evaluar(v.escenarioId, s.paralelo, s.bloque, hasta));
      this.evaluacion.set(ev);
      // Por defecto, la misma sala si está libre; si no, la primera donde cabe.
      const sala = ev.salas.find((x) => x.misma) ?? ev.salas.find((x) => x.cabe) ?? ev.salas[0];
      this.salaElegida.set(sala?.nombre ?? null);
    });
  }

  async aplicar(): Promise<void> {
    const v = this.vista(), s = this.seleccion(), hasta = this.destino(), sala = this.salaElegida();
    if (!v || !s || hasta === null || !sala) return;
    await this.trabajar(async () => {
      try {
        const r = await firstValueFrom(this.api.aplicar(v.escenarioId,
          { paralelo: s.paralelo, bloqueDesde: s.bloque, bloqueHasta: hasta, sala, version: v.version }));
        const desde = v.bloques[s.bloque].etiqueta, hacia = v.bloques[hasta].etiqueta;
        this.cargar(r.escenario, false);
        this.movimientosAplicados.update((n) => n + 1);
        this.descartar();
        this.mensaje.set({
          tipo: 'ok',
          texto: `${s.paralelo}: ${desde} → ${hacia}, sala ${sala}${r.notaReplica}. ` +
            `Al repartir de nuevo cambian ${fmt(r.alumnosQueCambian / v.replicas)} alumnos; ` +
            `alumnos con choque: ${signo(r.deltaAlumnosConChoque)}.`,
        });
      } catch (e) {
        if (e instanceof ErrorApi && e.estado === 409) {
          // Otro cambio llegó antes: se recarga el horario vigente y no se aplica nada.
          this.cargar(await firstValueFrom(this.api.ver(v.escenarioId)), false);
          this.descartar();
        }
        throw e;
      }
    });
  }

  descartar(): void {
    this.seleccion.set(null);
    this.sugerencias.set([]);
    this.destino.set(null);
    this.evaluacion.set(null);
    this.salaElegida.set(null);
  }

  alternarAsignatura(clave: string): void {
    this.asignaturasVisibles.update((s) => {
      const nuevo = new Set(s);
      if (nuevo.has(clave)) nuevo.delete(clave);
      else nuevo.add(clave);
      return nuevo;
    });
  }

  mostrarSemestre(semestre: number | null, todas = false): void {
    const claves = [...this.semestres().entries()].filter(([, s]) => todas || s === semestre).map(([a]) => a);
    this.asignaturasVisibles.set(new Set(claves));
  }

  urlExportar(formato: 'csv' | 'xlsx'): string {
    const v = this.vista();
    return v ? this.api.urlExportar(v.escenarioId, formato) : '';
  }

  private cargar(vista: Vista, inicial: boolean): void {
    this.vista.set(vista);
    if (!inicial) return;
    this.resumenInicial.set(vista.resumen);
    this.movimientosAplicados.set(0);
    // R-UI-02: al iniciar se marca el primer semestre; sin semestres, se ven todas.
    const conSemestre = [...this.semestres().values()].filter((s): s is number => s !== null);
    if (conSemestre.length) this.mostrarSemestre(Math.min(...conSemestre));
    else this.mostrarSemestre(null, true);
  }

  private async trabajar(tarea: () => Promise<void>): Promise<void> {
    this.ocupado.set(true);
    try {
      await tarea();
    } catch (e) {
      this.mensaje.set({ tipo: 'error', texto: e instanceof ErrorApi ? e.detalle : 'Algo falló. Intenta de nuevo.' });
    } finally {
      this.ocupado.set(false);
    }
  }
}
