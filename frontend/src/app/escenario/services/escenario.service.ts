import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import {
  AlumnosConClase,
  AlumnosEnComun,
  CandidatosAgregar,
  CargaProfesores,
  ChoqueMallaAlumnos,
  Choques,
  ChoquesPares,
  Combinaciones,
  ConfiguracionGuardada,
  Diagnosticos,
  Entrada,
  Escenario,
  EstimacionAgregar,
  GenesisLibres,
  OpcionesEdicion,
  ParametrosEscritos,
  Prediccion,
  PrediccionGuardada,
  ProfesoresEscenario,
  Respuesta,
  RepartoAsignatura,
  RespuestaAnalisis,
  SalasLibres,
  Simulacion,
  SimulacionAgregar,
  Sugerencias,
  Vigencia,
} from '../interfaces/escenario';
import { esEdicion, esEscenario, responder } from '../utils/responder';

/** Lee y consulta un escenario guardado. Nunca lanza: los errores son un resultado. */
@Injectable({ providedIn: 'root' })
export class EscenarioService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  /** El id del último escenario importado o abierto en esta pestaña: lo abren los enlaces de la cabecera. */
  readonly ultimo = signal<string | undefined>(undefined);
  /** Se llegó a la lista porque el escenario que se veía ya no existe (`escenarioInterceptor`). */
  readonly noEncontrado = signal(false);

  /** El último de la pestaña, también después de recargar la página. */
  recordado(): string | null {
    try {
      return this.ultimo() ?? sessionStorage.getItem('docencia.ultimo');
    } catch {
      return null;
    }
  }

  /** Olvida el último escenario; con `id`, solo si es ese. */
  olvidar(id?: string): void {
    if (id !== undefined && this.recordado() !== id) return;
    this.ultimo.set(undefined);
    try {
      sessionStorage.removeItem('docencia.ultimo');
    } catch {
      /* Sin almacenamiento no hay nada que borrar. */
    }
  }

  leer(id: string): Observable<Respuesta<Escenario>> {
    return responder(this.http.get<unknown>(this.url(id)), esEscenario).pipe(
      tap((r) => r.ok && this.ultimo.set(id)),
    );
  }

  /**
   * Quién dicta cada actividad, con su origen, y los casos dudosos (13f). No necesita la predicción.
   * Lo lee la pantalla Profesores: fija `ultimo`, como `leer` (nota de la 16h).
   */
  profesores(id: string): Observable<Respuesta<ProfesoresEscenario>> {
    return responder(this.http.get<unknown>(`${this.url(id)}/profesores`), sonProfesores).pipe(
      tap((r) => r.ok && this.ultimo.set(id)),
    );
  }

  /** La carga de cada profesor (V-19). Sin `horasPorBloque`, las horas llegan en `null`. */
  cargaProfesores(id: string): Observable<Respuesta<CargaProfesores>> {
    return responder(this.http.get<unknown>(`${this.url(id)}/profesores/carga`), esCarga).pipe(
      tap((r) => r.ok && this.ultimo.set(id)),
    );
  }

  /**
   * Cuántas horas vale un bloque, para la carga. No pide regenerar la fotografía. Va tal como se
   * escribió si no se lee como número: el error es el de la API (`{codigo, mensaje}`, 13h).
   */
  fijarHorasPorBloque(
    id: string,
    version: number,
    horasPorBloque: number | string,
  ): Observable<Respuesta<ConfiguracionGuardada>> {
    const pedido = this.http.patch<unknown>(`${this.url(id)}/configuracion`, {
      version,
      horasPorBloque,
    });
    return responder(pedido, esConfiguracion);
  }

  /** Quita las horas por bloque: la carga vuelve a verse en bloques (13h). */
  quitarHorasPorBloque(id: string, version: number): Observable<Respuesta<ConfiguracionGuardada>> {
    const pedido = this.http.patch<unknown>(`${this.url(id)}/configuracion`, {
      version,
      quitarHorasPorBloque: true,
    });
    return responder(pedido, esConfiguracion);
  }

  /** La última predicción y sus parámetros. */
  leerPrediccion(id: string): Observable<Respuesta<PrediccionGuardada>> {
    return responder(
      this.http.get<unknown>(`${this.url(id)}/prediccion`),
      esPrediccionGuardada,
    ).pipe(tap((r) => r.ok && this.ultimo.set(id)));
  }

  /** Con los parámetros guardados o, la primera vez, los que trae la API por defecto. */
  predecir(id: string, version: number): Observable<Respuesta<Prediccion>>;
  /** Con estos parámetros, que quedan guardados con la predicción. */
  predecir(
    id: string,
    version: number,
    parametros: ParametrosEscritos,
  ): Observable<Respuesta<PrediccionGuardada>>;
  predecir(
    id: string,
    version: number,
    parametros?: ParametrosEscritos,
  ): Observable<Respuesta<Prediccion | PrediccionGuardada>> {
    const url = `${this.url(id)}/prediccion`;
    return parametros
      ? responder(this.http.post<unknown>(url, { version, parametros }), esPrediccionGuardada)
      : responder(this.http.post<unknown>(url, { version }), esPrediccion);
  }

  /**
   * Los choques por bloque entre esas clases o, sin ellas, entre todas las del horario. Sin
   * predicción, solo los de malla.
   */
  choques(id: string, visibles?: Entrada[]): Observable<Respuesta<Choques>> {
    const clases = visibles?.map(({ fila, columna }) => ({ fila, columna }));
    const url = `${this.url(id)}/choques`;
    return responder(this.http.post<unknown>(url, clases ? { clases } : {}), sonChoques);
  }

  /** Todos los pares con choque del horario, en alumnos simulados. Necesita la predicción al día. */
  pares(id: string): Observable<Respuesta<ChoquesPares>> {
    return responder(this.http.get<unknown>(`${this.url(id)}/choques/pares`), sonPares);
  }

  /**
   * Los diagnósticos de todo el horario. No necesitan la predicción. Con `carreras`, los choques
   * de malla son solo los de esas carreras.
   */
  diagnosticos(id: string, carreras: string[] = []): Observable<Respuesta<Diagnosticos>> {
    const pedido = this.http.get<unknown>(`${this.url(id)}/diagnosticos`, {
      params: { carreras },
    });
    return responder(pedido, sonDiagnosticos);
  }

  /** ¿Se pueden tomar juntas? Con muchas asignaturas y ninguna combinación libre, tarda segundos. */
  combinaciones(id: string, asignaturas: string[]): Observable<Respuesta<Combinaciones>> {
    const url = `${this.url(id)}/diagnosticos/combinaciones`;
    return responder(this.http.get<unknown>(url, { params: { asignaturas } }), sonCombinaciones);
  }

  /** Qué hace la simulación con quienes llevan los dos paralelos de un choque de malla. */
  mallaAlumnos(id: string, a: string, b: string): Observable<Respuesta<ChoqueMallaAlumnos>> {
    const url = `${this.url(id)}/diagnosticos/malla`;
    return responder(this.http.get<unknown>(url, { params: { a, b } }), esMallaAlumnos);
  }

  /** Cómo se reparten los alumnos de una asignatura entre sus paralelos. Necesita la predicción. */
  reparto(id: string, asignatura: string): Observable<Respuesta<RepartoAsignatura>> {
    const url = `${this.url(id)}/diagnosticos/reparto`;
    return responder(this.http.get<unknown>(url, { params: { asignatura } }), esReparto);
  }

  /**
   * Las salas vacías de un bloque. Con la `columna` de una clase, primero su misma sala; con
   * `estudiantes` (la matrícula, Est.), cada una dice si `cabe` y van primero las que caben.
   */
  salasLibres(
    id: string,
    bloque: number,
    columna?: number,
    estudiantes?: number | null,
  ): Observable<Respuesta<SalasLibres>> {
    const url = `${this.url(id)}/salas-libres`;
    const params: Record<string, number> = { bloque };
    if (columna !== undefined) params['columna'] = columna;
    if (typeof estudiantes === 'number') params['estudiantes'] = estudiantes;
    return responder(this.http.get<unknown>(url, { params }), sonSalasLibres);
  }

  /** Cuántos alumnos comparte un paralelo con cada otro. Responde al instante (13e2). */
  alumnosEnComun(id: string, paralelo: string): Observable<Respuesta<AlumnosEnComun>> {
    const url = `${this.url(id)}/alumnos-en-comun`;
    return responder(this.http.get<unknown>(url, { params: { paralelo } }), sonAlumnosEnComun);
  }

  /** Las salas Génesis libres de cada bloque. No necesita la predicción. */
  genesisLibres(id: string): Observable<Respuesta<GenesisLibres>> {
    return responder(this.http.get<unknown>(`${this.url(id)}/genesis-libres`), sonGenesisLibres);
  }

  /**
   * De los alumnos de esas asignaturas, cuántos ya tienen clase en cada bloque, en alumnos
   * simulados. Necesita la fotografía al día.
   */
  alumnosConClase(id: string, asignaturas: string[]): Observable<Respuesta<AlumnosConClase>> {
    const url = `${this.url(id)}/alumnos-con-clase`;
    return responder(this.http.get<unknown>(url, { params: { asignaturas } }), sonConClase);
  }

  /** Lo que se le puede ofrecer a una clase: sus salas libres en el mismo bloque y si se pueden
   * invertir sus profesores (`GET …/ediciones`). */
  opcionesEdicion(
    id: string,
    { paralelo, bloque, columna }: Entrada,
  ): Observable<Respuesta<OpcionesEdicion>> {
    const url = `${this.url(id)}/ediciones`;
    const params = { paralelo, bloque, columna };
    return responder(this.http.get<unknown>(url, { params }), sonOpcionesEdicion);
  }

  /** ¿Las cifras son las del horario y la predicción de ahora? */
  vigencia(id: string): Observable<Respuesta<Vigencia>> {
    return responder(this.http.get<unknown>(`${this.url(id)}/vigencia`), esVigencia);
  }

  /** Los destinos de una clase, en orden y con los bloqueados al final. Puede tardar segundos. */
  sugerencias(
    id: string,
    { paralelo, bloque }: Entrada,
    profesorSupuesto?: string,
  ): Observable<Respuesta<Sugerencias>> {
    const pedido = { paralelo, bloqueDesde: bloque, ...(profesorSupuesto && { profesorSupuesto }) };
    return responder(
      this.http.post<unknown>(`${this.url(id)}/sugerencias`, pedido),
      sonSugerencias,
    );
  }

  /**
   * Cómo quedaría el semestre con la clase en otro bloque. No guarda nada y puede tardar segundos.
   * Va sin sala: las cifras dependen solo del bloque.
   */
  simular(
    id: string,
    { paralelo, bloque, columna }: Entrada,
    destino: number,
    forma: Simulacion['forma'],
    profesorSupuesto?: string,
  ): Observable<Respuesta<Simulacion>> {
    const pedido = {
      paralelo,
      bloqueDesde: bloque,
      columna,
      destino,
      forma,
      ...(profesorSupuesto && { profesorSupuesto }),
    };
    return responder(this.http.post<unknown>(`${this.url(id)}/simular`, pedido), esSimulacion);
  }

  /** El análisis de una clase. Necesita la predicción. */
  analizar(id: string, clase: Entrada): Observable<Respuesta<RespuestaAnalisis>> {
    const { paralelo, bloque, fila, columna } = clase;
    return responder(
      // Sin los destinos: esta pantalla no los usa y son lo que más tarda (Sesión 13e).
      this.http.post<unknown>(`${this.url(id)}/analisis`, {
        paralelo,
        bloque,
        fila,
        columna,
        destinos: false,
      }),
      esAnalisis,
    );
  }

  /** Los paralelos a los que se les puede agregar una clase (R-ASG-02). No necesita la predicción. */
  candidatosAgregar(id: string): Observable<Respuesta<CandidatosAgregar>> {
    const url = `${this.url(id)}/agregar/candidatos`;
    return responder(this.http.get<unknown>(url), sonCandidatos);
  }

  /**
   * Cuántos inscritos pasarían a tener choque con una clase más en cada bloque, ya dividido por R.
   * `paralelo`: el id de `candidatosAgregar`. Necesita la fotografía al día.
   */
  estimacionAgregar(
    id: string,
    paralelo: string,
    estudiantes?: number | null,
  ): Observable<Respuesta<EstimacionAgregar>> {
    const url = `${this.url(id)}/agregar/estimacion`;
    const params: Record<string, string | number> = { paralelo };
    // Con la matrícula, las salas libres traen `cabe` (13h).
    if (typeof estudiantes === 'number') params['estudiantes'] = estudiantes;
    return responder(this.http.get<unknown>(url, { params }), esEstimacionAgregar);
  }

  /**
   * Cómo quedaría el semestre con la clase agregada. Valida como el cambio `agregar` y no guarda
   * nada. Va sin sala: la API usa la primera libre, y las cifras no dependen de ella.
   */
  simularAgregar(
    id: string,
    paralelo: string,
    actividad: string,
    destino: number,
  ): Observable<Respuesta<SimulacionAgregar>> {
    const url = `${this.url(id)}/agregar/simular`;
    return responder(
      this.http.post<unknown>(url, { paralelo, actividad, destino }),
      esSimulacionAgregar,
    );
  }

  private url(id: string): string {
    return `${this.apiUrl}/escenarios/${encodeURIComponent(id)}`;
  }
}

function esPrediccion(cuerpo: unknown): cuerpo is Prediccion {
  const p = cuerpo as Partial<Prediccion> | null;
  return (
    typeof p?.version === 'number' &&
    Array.isArray(p.avisos) &&
    esEdicion(p.edicion) &&
    Array.isArray(p.fotografia?.resumen?.choquesTop)
  );
}

function esPrediccionGuardada(cuerpo: unknown): cuerpo is PrediccionGuardada {
  const c = cuerpo as Partial<PrediccionGuardada> | null;
  const p = c?.prediccion;
  return (
    typeof c?.version === 'number' &&
    !!c.parametros?.INGRESOS &&
    !!c.parametrosPorDefecto?.INGRESOS &&
    (p === null ||
      (typeof p?.texto === 'string' &&
        [p.etiquetas, p.resumen?.encabezado, p.resumen?.totales, p.resumen?.matriz].every(
          Array.isArray,
        )))
  );
}

function sonChoques(cuerpo: unknown): cuerpo is Choques {
  const c = cuerpo as Partial<Choques> | null;
  return (
    typeof c?.version === 'number' &&
    esCifraONull(c.replicas) &&
    Array.isArray(c.bloques) &&
    c.bloques.every((b) => esCifraONull(b?.alumnosConChoque) && Array.isArray(b.malla))
  );
}

function sonPares(cuerpo: unknown): cuerpo is ChoquesPares {
  const c = cuerpo as Partial<ChoquesPares> | null;
  return (
    typeof c?.version === 'number' &&
    typeof c.replicas === 'number' &&
    Array.isArray(c.pares) &&
    c.pares.every((p) => typeof p?.alumnos === 'number' && Array.isArray(p.bloques))
  );
}

function sonDiagnosticos(cuerpo: unknown): cuerpo is Diagnosticos {
  const d = cuerpo as Partial<Diagnosticos> | null;
  const sobrecupo = d?.distribucion?.sobrecupo;
  const filtro = d?.filtro;
  return (
    typeof d?.version === 'number' &&
    esCifraONull(d.replicas) &&
    typeof sobrecupo?.clases === 'number' &&
    typeof sobrecupo.alumnos === 'number' &&
    typeof d.hayDatos === 'object' &&
    d.hayDatos !== null &&
    [
      d.distribucion?.sobrecupoPorClase,
      d.malla,
      d.profesores,
      d.a3,
      d.salasPropias?.sugerencias,
      d.distribucion?.sugerencias,
      d.fuera?.grupos,
      d.fuera?.reservas,
      d.horas,
      d.paralelosSinClases,
      d.avisosForma,
    ].every(Array.isArray) &&
    d.profesores!.every((p) => Array.isArray(p?.noDisp) && Array.isArray(p.dobles)) &&
    (filtro === null ||
      ([filtro?.fuera, filtro?.dudosos].every(Array.isArray) &&
        (filtro!.sinParalelo === null || Array.isArray(filtro!.sinParalelo))))
  );
}

function sonCombinaciones(cuerpo: unknown): cuerpo is Combinaciones {
  const c = cuerpo as Partial<Combinaciones> | null;
  const r = c?.combinaciones;
  return (
    typeof c?.version === 'number' &&
    typeof r?.total === 'number' &&
    typeof r.sinChoque === 'number' &&
    [r.asignaturas, r.sinParalelos, r.mejores].every(Array.isArray)
  );
}

function esMallaAlumnos(cuerpo: unknown): cuerpo is ChoqueMallaAlumnos {
  const m = cuerpo as Partial<ChoqueMallaAlumnos> | null;
  return (
    typeof m?.version === 'number' && typeof m.texto === 'string' && Array.isArray(m.resaltados)
  );
}

function esReparto(cuerpo: unknown): cuerpo is RepartoAsignatura {
  const r = cuerpo as Partial<RepartoAsignatura> | null;
  return (
    typeof r?.version === 'number' &&
    typeof r.replicas === 'number' &&
    (r.reparto === null || Array.isArray(r.reparto?.filas)) &&
    typeof r.diagnosticos === 'object' &&
    r.diagnosticos !== null
  );
}

function sonSalasLibres(cuerpo: unknown): cuerpo is SalasLibres {
  const s = cuerpo as Partial<SalasLibres> | null;
  return typeof s?.version === 'number' && Array.isArray(s.salas);
}

function sonAlumnosEnComun(cuerpo: unknown): cuerpo is AlumnosEnComun {
  const a = cuerpo as Partial<AlumnosEnComun> | null;
  return (
    typeof a?.version === 'number' &&
    typeof a.replicas === 'number' &&
    Array.isArray(a.comunes) &&
    a.comunes.every((c) => typeof c?.paralelo === 'string' && typeof c.alumnos === 'number')
  );
}

function sonGenesisLibres(cuerpo: unknown): cuerpo is GenesisLibres {
  const g = cuerpo as Partial<GenesisLibres> | null;
  return (
    typeof g?.version === 'number' &&
    Array.isArray(g.bloques) &&
    g.bloques.every((b) => typeof b?.bloque === 'number' && Array.isArray(b.salas))
  );
}

function sonConClase(cuerpo: unknown): cuerpo is AlumnosConClase {
  const c = cuerpo as Partial<AlumnosConClase> | null;
  return (
    typeof c?.version === 'number' &&
    typeof c.replicas === 'number' &&
    typeof c.total === 'number' &&
    Array.isArray(c.sinParalelos) &&
    Array.isArray(c.porBloque) &&
    c.porBloque.every((b) => typeof b?.bloque === 'number' && typeof b.alumnos === 'number')
  );
}

function sonOpcionesEdicion(cuerpo: unknown): cuerpo is OpcionesEdicion {
  const o = cuerpo as Partial<OpcionesEdicion> | null;
  return (
    typeof o?.version === 'number' &&
    Array.isArray(o.salasMismoBloque) &&
    typeof o.puedeInvertir === 'boolean'
  );
}

function esVigencia(cuerpo: unknown): cuerpo is Vigencia {
  const v = cuerpo as Partial<Vigencia> | null;
  return (
    typeof v?.version === 'number' && typeof v.alDia === 'boolean' && typeof v.motivo === 'string'
  );
}

function sonSugerencias(cuerpo: unknown): cuerpo is Sugerencias {
  const s = cuerpo as Partial<Sugerencias> | null;
  return (
    typeof s?.version === 'number' &&
    typeof s.replicas === 'number' &&
    Array.isArray(s.sugerencias) &&
    s.sugerencias.every(
      (x) =>
        typeof x?.idHasta === 'number' &&
        typeof x.deltaAlumnosConChoque === 'number' &&
        Array.isArray(x.conflictosDetallados),
    )
  );
}

function esSimulacion(cuerpo: unknown): cuerpo is Simulacion {
  const s = cuerpo as Partial<Simulacion> | null;
  return (
    typeof s?.version === 'number' &&
    [
      s.delta,
      s.deltaVentanas,
      s.deltaDesbalance,
      s.antes?.alumnosConChoque,
      s.despues?.alumnosConChoque,
    ].every((x) => typeof x === 'number')
  );
}

function esCifraONull(valor: unknown): boolean {
  return valor === null || typeof valor === 'number';
}

function esAnalisis(cuerpo: unknown): cuerpo is RespuestaAnalisis {
  const c = cuerpo as Partial<RespuestaAnalisis> | null;
  const a = c?.analisis;
  return (
    typeof c?.version === 'number' &&
    typeof c.replicas === 'number' &&
    typeof a?.inscritos === 'number' &&
    [a.advertencias, a.bloquesParalelo, a.conflictos?.filas].every(Array.isArray) &&
    (a.reparto === null || Array.isArray(a.reparto?.filas))
  );
}

function sonCandidatos(cuerpo: unknown): cuerpo is CandidatosAgregar {
  const c = cuerpo as Partial<CandidatosAgregar> | null;
  return (
    typeof c?.version === 'number' &&
    [c.sinHorario, c.faltanHoras, c.prestacionSinHorario].every(
      (lista) =>
        Array.isArray(lista) &&
        lista.every((x) => typeof x?.paralelo === 'string' && typeof x.faltan === 'object'),
    )
  );
}

function esEstimacionAgregar(cuerpo: unknown): cuerpo is EstimacionAgregar {
  const e = cuerpo as Partial<EstimacionAgregar> | null;
  return (
    typeof e?.version === 'number' &&
    typeof e.paralelo === 'string' &&
    (e.bloques === null ||
      (Array.isArray(e.bloques) &&
        e.bloques.every((b) => typeof b?.bloque === 'number' && typeof b.alumnos === 'number'))) &&
    Array.isArray(e.salasLibres) &&
    e.salasLibres.every((x) => typeof x?.bloque === 'number' && Array.isArray(x.salas)) &&
    typeof e.profesorDeLaClase === 'object' &&
    e.profesorDeLaClase !== null
  );
}

function esSimulacionAgregar(cuerpo: unknown): cuerpo is SimulacionAgregar {
  const s = cuerpo as Partial<SimulacionAgregar> | null;
  return (
    typeof s?.version === 'number' &&
    [s.delta, s.deltaChoques, s.antes?.alumnosConChoque, s.despues?.alumnosConChoque].every(
      (x) => typeof x === 'number',
    )
  );
}

function sonProfesores(cuerpo: unknown): cuerpo is ProfesoresEscenario {
  const p = cuerpo as Partial<ProfesoresEscenario> | null;
  return (
    typeof p?.version === 'number' &&
    Array.isArray(p.dudosos) &&
    Array.isArray(p.actividades) &&
    p.actividades.every((a) => typeof a?.paralelo === 'string' && Array.isArray(a.profesores))
  );
}

function esCarga(cuerpo: unknown): cuerpo is CargaProfesores {
  const c = cuerpo as Partial<CargaProfesores> | null;
  return (
    typeof c?.version === 'number' &&
    esCifraONull(c.horasPorBloque) &&
    Array.isArray(c.carga) &&
    c.carga.every(
      (f) => typeof f?.bloques === 'number' && esCifraONull(f.horas) && Array.isArray(f.paralelos),
    )
  );
}

function esConfiguracion(cuerpo: unknown): cuerpo is ConfiguracionGuardada {
  const c = cuerpo as Partial<ConfiguracionGuardada> | null;
  return (
    typeof c?.version === 'number' &&
    typeof c.configuracion === 'object' &&
    c.configuracion !== null
  );
}
