/**
 * Contrato de `/escenarios` (specs/escenario y specs/escenario-consultas). Solo lo que usan las
 * pantallas.
 */
import { Aviso, Informe } from './informe';

export interface Entrada {
  /** Id completo, por ejemplo `IER010-100`. Se muestra así: no se recorta ni se interpreta. */
  paralelo: string;
  /** 0 a 34: 7 por día, desde el lunes. */
  bloque: number;
  actividad: string;
  profesor: string;
  /** El texto de la celda. Para mostrar la sala, `salaVisible`. */
  sala: string;
  /** La sala como se muestra: numerada si se repite, o «A3★» si la clase pide esa sala. */
  salaVisible: string;
  pideA3: boolean;
  /** Quiénes dictan la clase. Vacío en ayudantías, réplicas y clases sin profesor. */
  profesores: string[];
  /** El texto original de la celda Curso. */
  texto: string;
  /** Índices desde 0. */
  fila: number;
  columna: number;
  replica: boolean;
  /** En una réplica, la `columna` de su sala real. */
  columnaReal: number | null;
  /**
   * Matrícula de la planilla (Est.) de su celda: **no se divide** por las réplicas. `null` si la
   * celda no trae un número positivo.
   */
  est: number | null;
}

/** Una celda que no entra en la semana: no está en las listas del semestre, o es una reserva. */
export interface Excluida {
  paralelo: string;
  texto: string;
  curso: string;
  bloque: number;
  fila: number;
  columna: number;
  /** La lista del semestre donde falta: la de asignaturas o la de paralelos. */
  motivo: 'asignatura' | 'paralelo';
}

export interface Catalogo {
  entradas: Entrada[];
  excluidas: Excluida[];
  /** Asignatura → sus paralelos. */
  cursoParalelos: Record<string, string[]>;
}

export interface Sala {
  /** Desde 1, a diferencia de `Entrada.columna`. */
  columna: number;
  nombre: string;
  /** El nombre, numerado si se repite. Es el que se muestra. */
  nombreVisible: string;
  /** `null` si la planilla no la trae: no se dice nada de ella. */
  capacidad: number | null;
  /** Una sala que se pide al sistema central (PISCIS). */
  pool: boolean;
  /** Marcada «GENESIS» en la planilla. */
  genesis: boolean;
  /** Si es la réplica de otra sala, la `columna` (desde 1) de esa sala real. */
  replicaDe: number | null;
}

/** Lo que se sabe de una asignatura. Los textos que faltan llegan vacíos. */
export interface Asignatura {
  asignatura: string;
  nombre: string;
  semestre: string;
  carreras: string[];
  tipo: string;
}

export interface Profesor {
  sigla: string;
  nombre: string;
  /** Vacío si no se sabe. */
  tipo: 'PLANTA' | 'AGREGADO' | '';
  /**
   * Bloques de la grilla donde no está disponible. Vacío también si la planilla no trae las columnas
   * de disponibilidad (`Diagnosticos.hayDatos.disponibilidad`).
   */
  noPuede: number[];
}

/** Quien tiene clases y no tiene sigla: sin disponibilidad (R-PRO-04). */
export interface ProfesorSinSigla {
  nombre: string;
  tipo: Profesor['tipo'];
}

/** Cifras por semestre: **ya vienen divididas por las réplicas**. Solo se les da formato. */
export interface ResumenFotografia {
  alumnos: number;
  alumnosConChoque: number;
  porcentajeConChoque: number;
  choques: number;
  ventanasPorAlumno: number;
  desbalance: number;
  /** Los pares de paralelos que más alumnos tienen a la vez: hasta 10. No dice si hay más. */
  choquesTop: ParConChoque[];
}

/** Ya dividido por las réplicas, como el resto del resumen. */
export interface ParConChoque {
  a: string;
  b: string;
  /** El mayor de sus bloques. */
  alumnos: number;
  bloques: { idBloque: number; alumnos: number }[];
}

export interface Fotografia {
  resumen: ResumenFotografia;
  replicas: number;
  busquedaLocal: boolean;
}

export interface Escenario {
  escenarioId: string;
  version: number;
  catalogo: Catalogo;
  salas: Sala[];
  /** Las que tienen clases y las de la lista del semestre. */
  asignaturas: Asignatura[];
  /** La tabla sigla/profesor. */
  profesores: Profesor[];
  /** Bloques de la clave protegida. */
  bloquesProtegidos: number[];
  /**
   * Quienes tienen clases y no están en la tabla de siglas, con su tipo del DIRECTORIO (13h). Lo
   * trae la API; opcional porque las respuestas de prueba anteriores no lo escriben.
   */
  profesoresSinSigla?: ProfesorSinSigla[];
  avisos: Aviso[];
  /** El de la importación: qué filas y clases no se cargaron. */
  informe: Informe;
  /** `null` si todavía no se genera la predicción. */
  fotografia: Fotografia | null;
  edicion: Edicion;
}

/** Los cambios hechos en la app, ya guardados en el servidor. */
export interface Edicion {
  /**
   * En orden. Se muestran con `textoPendiente` (`escenario/utils/cambio.ts`): `texto` dice qué se
   * hizo, salvo en el cambio `profesores`, donde es lo que se escribe en la planilla y lo que se
   * hizo va en `descripcion`.
   */
  pendientes: { texto: string; descripcion?: string; tipo?: string }[];
  /** Cuántas veces se puede deshacer. No es el largo de `pendientes`. */
  porDeshacer: number;
}

/** Lo que cambia en el escenario al generar la predicción. */
export type Prediccion = Pick<Escenario, 'escenarioId' | 'version' | 'avisos' | 'edicion'> & {
  fotografia: Fotografia;
};

/** Los 11 parámetros de la predicción, con los nombres del motor (specs/interfaz-prediccion). */
export interface Parametros {
  N_SIMULACIONES: number;
  SEMILLA: number;
  MAX_CREDITOS: number;
  RUIDO_PROB: number;
  RUIDO_PRIORIDAD: number;
  PESO_PRERREQ: number;
  PROB_DEL_CURSO_REAL: boolean;
  N_OPTATIVOS: number;
  /** Carrera → alumnos nuevos de primer año. */
  INGRESOS: Record<string, number>;
  PERIODO_IMPAR: boolean;
  RESTRINGIR_HOM_ADELANTO: boolean;
}

/** Los mismos, como se escriben y se envían: los números van en texto y los revisa la API. */
export type ParametrosEscritos = {
  [K in keyof Parametros]: Parametros[K] extends boolean
    ? boolean
    : Parametros[K] extends number
      ? string
      : Record<string, string>;
};

/** Una asignatura de una malla: una fila de la matriz, y también una columna. */
export interface EtiquetaPrediccion {
  clave: string;
  carrera: string;
  sem: number | string;
}

/** Las filas van en el orden de `etiquetas`. **Nada de esto se divide por las réplicas.** */
export interface ResumenPrediccion {
  /** Los nombres de los totales y, en la segunda fila, su unidad. */
  encabezado: string[][];
  /** Por réplica, salvo `max_real`, que son alumnos. */
  totales: number[][];
  /** De 0 a 1: de quienes toman la asignatura de la fila, qué parte toma la de la columna. */
  matriz: number[][];
}

export interface ResultadoPrediccion {
  replicas: number;
  etiquetas: EtiquetaPrediccion[];
  resumen: ResumenPrediccion;
  /** El resumen en palabras, con saltos de línea. Se muestra tal cual. */
  texto: string;
}

/** La última predicción con sus parámetros o, si no hay ninguna, los de defecto. */
export interface PrediccionGuardada {
  escenarioId: string;
  version: number;
  parametros: Parametros;
  prediccion: ResultadoPrediccion | null;
  /** Los que usa el motor si no se cambia nada: los del botón «Valores por defecto». */
  parametrosPorDefecto: Parametros;
}

/** Dos asignaturas del mismo semestre y de una misma carrera en el mismo bloque. */
export interface ChoqueMalla {
  a: string;
  b: string;
  semestre: string;
  carreras: string[];
  /** Una de las dos tiene un solo paralelo. */
  sinAlternativa: boolean;
}

export interface ChoquesBloque {
  bloque: number;
  alumnosConChoque: number | null;
  malla: ChoqueMalla[];
}

/**
 * Los choques entre las clases pedidas, solo en los bloques donde hay alguno. **En alumnos
 * simulados: se dividen por `replicas` al mostrarlos.** Sin una fotografía al día, `replicas` y
 * `alumnosConChoque` son `null`.
 */
export interface Choques {
  version: number;
  replicas: number | null;
  bloques: ChoquesBloque[];
}

/** Una celda «RESERV…»: ocupa su sala en ese bloque. Índices desde 0. */
export interface Reserva {
  fila: number;
  columna: number;
  bloque: number;
  /** El nombre de la sala en la grilla, sin numerar. */
  sala: string;
  texto: string;
}

/** Una clase como la entregan los diagnósticos: `columna` desde 0, como en `Entrada`. */
export interface ClaseDiagnostico {
  paralelo: string;
  bloque: number;
  actividad: string;
  profesor: string;
  sala: string;
  fila: number;
  columna: number;
  replica: boolean;
}

/** Dos asignaturas del mismo semestre y carrera en el mismo bloque, de todo el horario. */
export interface ChoqueMallaTodos extends ChoqueMalla {
  bloques: number[];
  /** Cuántas combinaciones de paralelos de las dos no chocan. `null` si es `sinAlternativa`. */
  combinaciones: { sinChoque: number; total: number } | null;
}

/** Una clase de un profesor en un bloque con conflicto. `columna` desde 0. */
export interface ClaseProfesor {
  paralelo: string;
  actividad: string;
  /** La celda Profesores tal como viene. */
  texto: string;
  conTaller: boolean;
  columna: number;
}

export interface ConflictoProfesor {
  /** El bloque (0 a 34). */
  id: number;
  clases: ClaseProfesor[];
}

/** Un cambio de sala dentro de un bloque que baja el sobrecupo. Columnas desde 0. */
export interface CambioDistribucion {
  id: number;
  tipo: 'mover' | 'intercambio';
  a: { e: ClaseDiagnostico; est: number; de: number; a: number };
  /** Solo en un intercambio. */
  b?: { e: ClaseDiagnostico; est: number; de: number; a: number };
  /** Alumnos de más en el bloque, antes y después (matrícula de la planilla). */
  antes: number;
  despues: number;
}

/** Celdas de la grilla que no entran en la simulación, agrupadas por texto. */
export interface GrupoFuera {
  /** El título del grupo, que ya trae la hoja de asignaturas usada. */
  tipo: string;
  texto: string;
  motivo: string;
  curso: string;
  celdas: { fila: number; columna: number; bloque: number }[];
}

/** Las horas de un paralelo contra las de MALLAS. */
export interface HorasParalelo {
  paralelo: string;
  curso: string;
  tipos: { tipo: string; tiene: number; debe: number }[];
  faltan: number;
  sobran: number;
  /** Actividades que tiene y que la malla no pide. */
  otras: string[];
  /** El total calza, pero no por tipo. */
  impar: boolean;
  sinHorario: boolean;
  /** «cátedra 2/4 · ayudantía 0/2»: las que tiene y las que pide la malla. */
  texto: string;
}

/** Lo que dice la lista del semestre de las asignaturas del horario (`pfTextoFiltroAsignaturas_`). */
export interface FiltroAsignaturas {
  /** La hoja usada: «Asignaturas2027-1». */
  hoja: string;
  asignaturas: number;
  /** Textos de la grilla que no están en la lista. Incluye las reservas. */
  fuera: string[];
  /** Paralelos de la grilla que no están en CursosYProfes, por asignatura. */
  dudosos: { curso: string; paralelos: string[] }[];
  /**
   * Asignaturas de la lista sin paralelo en el horario. `pedidos`, en alumnos simulados: **se
   * divide por `replicas`**. `null` sin predicción.
   */
  sinParalelo: { curso: string; pedidos: number; paralelosFuera: string[] }[] | null;
}

/**
 * Los diagnósticos que no necesitan elegir nada (`GET …/diagnosticos`). No dependen de la
 * predicción y **nada de esto se divide por las réplicas**, salvo `filtro.sinParalelo[].pedidos`.
 */
export interface Diagnosticos {
  version: number;
  /** `null` sin predicción. */
  replicas: number | null;
  /** Filtrados por las carreras pedidas, si se pidieron. */
  malla: ChoqueMallaTodos[];
  /** Solo los que tienen algún conflicto. `noDisp`: sus clases donde no está disponible. */
  profesores: {
    nombre: string;
    dobles: ConflictoProfesor[];
    noDisp: ConflictoProfesor[];
    bloqueado: boolean;
  }[];
  /** Las clases que piden A3, por bloque. Más de una en un bloque es un error. */
  a3: { bloque: number; clases: ClaseDiagnostico[] }[];
  /** Clases en una sala del pool (PISCIS) que caben en una sala propia libre del mismo bloque. */
  salasPropias: {
    sugerencias: {
      e: ClaseDiagnostico;
      /** Matrícula de la planilla (Est.). */
      est: number;
      /** `columna` desde 1, como en `Sala`. */
      sala: { columna: number; nombre: string; capacidad: number | null; genesis: boolean };
      cabe: boolean;
      /** Cátedra o taller; si no, ayudantía o laboratorio. */
      principal: boolean;
    }[];
    /** Las que tienen sala propia libre, pero más chica. */
    piscisSinEspacio: number;
  };
  /** Con la matrícula de la planilla (Est.), no simulada. */
  distribucion: {
    sugerencias: CambioDistribucion[];
    sobrecupo: { clases: number; alumnos: number };
    /** Cada clase con sobrecupo, en el orden del catálogo. Su suma de `faltan` es `sobrecupo.alumnos`. */
    sobrecupoPorClase: ClaseConSobrecupo[];
  };
  fuera: { grupos: GrupoFuera[]; reservas: Reserva[] };
  /** Los paralelos cuyas horas no calzan con MALLAS. */
  horas: HorasParalelo[];
  /** Paralelos de CursosYProfes sin ninguna clase en el horario. */
  paralelosSinClases: string[];
  /** `null` si no hay lista del semestre. */
  filtro: FiltroAsignaturas | null;
  /** Avisos si la grilla no tiene la forma esperada. */
  avisosForma: string[];
  /**
   * Si la planilla trae lo que necesita cada control: con `false`, un control vacío no quiere decir
   * que esté bien (specs/consultas-interfaz, «Qué dato usa cada control»).
   */
  hayDatos: HayDatos;
}

export interface HayDatos {
  /** Columnas de disponibilidad: «Profesor no disponible» y `Profesor.noPuede`. */
  disponibilidad: boolean;
  /** Horas en MALLAS: «Horas que faltan». */
  horasMallas: boolean;
  /** Alguna sala con capacidad: «Sala con sobrecupo». */
  capacidades: boolean;
  semestres: boolean;
  carreras: boolean;
  listaSemestre: boolean;
  paralelosCursos: boolean;
}

/** Matrícula de la planilla y cupos de la sala: **nada se divide** por las réplicas. */
export interface ClaseConSobrecupo {
  paralelo: string;
  bloque: number;
  /** Índices desde 0, como en `Entrada`. */
  fila: number;
  columna: number;
  est: number;
  capacidad: number;
  /** Alumnos de más. */
  faltan: number;
}

/**
 * Todos los pares de paralelos con choque (`GET …/choques/pares`), también los de dos cursos de
 * servicio. Las cifras van en **alumnos simulados**: se dividen por `replicas`.
 */
export interface ChoquesPares {
  version: number;
  replicas: number;
  pares: {
    a: string;
    b: string;
    /** El mayor de sus bloques. */
    alumnos: number;
    /** Los dos son cursos de servicio: no salen en `choquesTop`. */
    servicio: boolean;
    bloques: { idBloque: number; alumnos: number }[];
  }[];
}

/** La mejor combinación de paralelos, una por asignatura. */
export interface Combinacion {
  paralelos: string[];
  choques: number;
  /** Ventanas a la semana: no se divide. */
  ventanas: number;
}

/** ¿Se pueden tomar juntas? (R-DIA-01). Cuenta combinaciones, no alumnos: nada se divide. */
export interface Combinaciones {
  version: number;
  combinaciones: {
    /** Las que entraron, en el orden de búsqueda. */
    asignaturas: string[];
    /** Las pedidas que no tienen paralelos en el horario: no entran. */
    sinParalelos: string[];
    total: number;
    sinChoque: number;
    /** La búsqueda se detuvo antes de terminar. */
    cortado: boolean;
    minChoques: number;
    mejores: Combinacion[];
    /** Solo si `sinChoque` es 0: pares que chocan con cualquier paralelo. */
    siempreChocan?: { a: string; b: string }[];
    /** Solo si `sinChoque` es 0: sin cuál de ellas sí se puede. */
    sinEstaSePuede?: string[];
  };
}

/** Qué hace la simulación con quienes llevan las dos asignaturas de un choque de malla. */
export interface ChoqueMallaAlumnos {
  version: number;
  choque: ChoqueMalla & { bloques: number[] };
  /** La frase completa, ya dividida por R. */
  texto: string;
  /** Partes de `texto` que van destacadas; `clase: 'peor'` en rojo. */
  resaltados: { texto: string; clase: string | null }[];
}

/** El reparto de una asignatura. `reparto`: `null` si tiene un solo paralelo. */
export interface RepartoAsignatura {
  version: number;
  replicas: number;
  reparto: Reparto | null;
  /** Una frase por paralelo, ya dividida por R. */
  diagnosticos: Record<string, string>;
}

/** Las salas vacías de un bloque. Las réplicas no vienen. */
export interface SalasLibres {
  version: number;
  bloque: number;
  salas: SalaLibre[];
}

export interface SalaLibre {
  /** Desde 1, como en `Sala`. */
  columna: number;
  nombre: string;
  capacidad: number | null;
  genesis: boolean;
  /** La misma sala de la clase por la que se preguntó. */
  misma: boolean;
  /**
   * Le cabe la matrícula (`estudiantes`) que se mandó, o no se sabe (sin `estudiantes` o sin
   * capacidad). Lo decide la API (R-MOV-07): la pantalla no compara.
   */
  cabe: boolean;
}

/** Lo que se le puede ofrecer a una clase (`GET …/ediciones`, 13c). */
export interface OpcionesEdicion {
  version: number;
  /** Las salas vacías de su bloque, sin réplicas, ordenadas como en R-MOV-07. */
  salasMismoBloque: SalaMismoBloque[];
  /** Tiene cátedra y taller con profesores distintos: se pueden invertir (R-EDI-05). */
  puedeInvertir: boolean;
}

export interface SalaMismoBloque {
  /** Desde 1, como en `Sala`: es el `salaDestino` del cambio `sala`. */
  columna: number;
  nombre: string;
  capacidad: number | null;
  genesis: boolean;
  /** Le cabe la matrícula de la planilla (Est.) de la clase, o no se sabe. */
  cabe: boolean;
}

/** El estado de la fotografía contra el horario y la predicción de ahora (R-VIG). */
export interface Vigencia {
  version: number;
  alDia: boolean;
  /** Vacío si está al día. */
  motivo: string;
}

export interface Conflicto {
  /** «ocupado» y «clave_protegida» bloquean; «no_disponible» pide aceptar. */
  codigo: string;
  texto: string;
  profesor?: string;
  /** `duro` o `blando` (V-07), donde la API lo trae. */
  tipo?: string;
  /** En `ocupado`, los paralelos que ya dicta en ese bloque. */
  paralelos?: string[];
}

/** Un destino posible. **`delta…`, en alumnos simulados: se divide por `replicas`.** */
export interface Sugerencia {
  idHasta: number;
  deltaAlumnosConChoque: number;
  conflictosDetallados: Conflicto[];
  bloqueado: boolean;
  motivo: string | null;
  /**
   * Cuántos alumnos con choque quedarían, estimado (13e2). **Alumnos simulados: se divide por
   * `replicas`.** Opcional: un servidor anterior no lo trae.
   */
  alumnosConChoqueDespues?: number;
}

/** Los destinos de una clase, en el orden en que se ofrecen (R-MOV-05), los bloqueados al final. */
export interface Sugerencias {
  version: number;
  replicas: number;
  /** Un curso de servicio: no tiene sugerencias. */
  externo: boolean;
  sugerencias: Sugerencia[];
  /** Alumnos con algún choque hoy, en alumnos simulados (13e2). */
  alumnosConChoqueAhora?: number;
}

/**
 * Las salas Génesis libres de cada bloque de la grilla (`GET …/genesis-libres`, 13e). Un bloque que
 * no está en la grilla no viene.
 */
export interface GenesisLibres {
  version: number;
  bloques: { bloque: number; salas: SalaLibre[] }[];
}

/**
 * De los alumnos de unas asignaturas, cuántos ya tienen clase en cada bloque
 * (`GET …/alumnos-con-clase`, 13e). **En alumnos simulados: se dividen por `replicas`.**
 */
export interface AlumnosConClase {
  version: number;
  replicas: number;
  /** Los que llevan alguna de las asignaturas. */
  total: number;
  /** Solo los bloques con alguno. */
  porBloque: { bloque: number; alumnos: number }[];
  /** Las pedidas que no tienen paralelos: no suman. */
  sinParalelos: string[];
}

/**
 * Cuántos alumnos comparte un paralelo con cada otro (`GET …/alumnos-en-comun`, 13e2). Solo los
 * que comparten alguno. **`alumnos`, en alumnos simulados: se divide por `replicas`.**
 */
export interface AlumnosEnComun {
  version: number;
  replicas: number;
  paralelo: string;
  comunes: { paralelo: string; alumnos: number }[];
}

type CifrasSimulacion = Pick<
  ResumenFotografia,
  'alumnosConChoque' | 'choques' | 'ventanasPorAlumno' | 'desbalance'
>;

/** El semestre antes y después de mover una clase. **Ya viene dividido por las réplicas.** */
export interface Simulacion {
  version: number;
  /** Repartir de nuevo a todos los alumnos o mover solo a los afectados (ARQUITECTURA A8). */
  forma: 'repartir' | 'afectados';
  antes: CifrasSimulacion;
  despues: CifrasSimulacion;
  /** La diferencia de alumnos con choque. */
  delta: number;
  deltaVentanas: number;
  deltaDesbalance: number;
  /** Solo en «afectados». */
  reubicados: number | null;
  /** La diferencia de choques (13e2). Opcional: un servidor anterior no la trae. */
  deltaChoques?: number;
  /** Cuántos alumnos cambian de paralelo con «repartir» (13e2); `null` con «afectados». */
  cambianDeParalelo?: number | null;
}

/**
 * El análisis de una clase. **Las cifras de alumnos van en alumnos simulados: se dividen por
 * `replicas` al mostrarlas.** Las horas, las ventanas y las frases, no.
 */
export interface Analisis {
  inscritos: number;
  alumnosConChoque: number;
  advertencias: string[];
  /** Vacía si no hay nada que decir. */
  notaProfesor: string;
  bloquesParalelo: {
    idBloque: number;
    actividades: string[];
    actual: boolean;
    alumnosConChoque: number;
  }[];
  horasMalla: { texto: string; faltan: number; sobran: number; impar: boolean } | null;
  /** Hasta 8 paralelos con los que choca en este bloque. */
  conflictos: {
    filas: { con: string; idBloque: number; alumnos: number; tambienEn: { idBloque: number }[] }[];
  };
  /** `null` si la asignatura tiene un solo paralelo o es un curso de servicio. */
  reparto: Reparto | null;
  diagnosticoReparto: string;
}

/** Cómo se reparten los alumnos de una asignatura entre sus paralelos. */
export interface Reparto {
  curso: string;
  total: number;
  filas: {
    paralelo: string;
    /** El número real, como se muestra. */
    numero: string;
    alumnos: number;
    chocarian: number;
    leConviene: number;
    causas: { con: string; bloques: string[]; alumnos: number }[];
    /** Promedio por alumno: no se divide. */
    ventanas: number;
  }[];
}

export interface RespuestaAnalisis {
  version: number;
  replicas: number;
  analisis: Analisis;
}

export interface Falla {
  /** El `codigo` de la API, o vacío si la falla no viene de ella. */
  codigo: string;
  mensaje: string;
}

export type Respuesta<T> = { ok: true; valor: T } | { ok: false; falla: Falla };

/** Un paralelo al que se le puede agregar una clase (R-ASG-02, `GET …/agregar/candidatos`, 13e). */
export interface Candidato {
  /** El id, como lo pide el resto de la API (`AAA1001-02`). */
  paralelo: string;
  /** Como se escribe en la planilla (`AAA1001-2`). */
  texto: string;
  asignatura: string;
  /** Las horas que le faltan por tipo (`CATEDRA`…), según MALLAS. No dependen de R. */
  faltan: Record<string, number>;
  totalFaltante: number;
  /** `ausente`: MALLAS no trae sus horas; `cero`: le asigna 0; `presente`. */
  mallas: string;
}

/** Los candidatos para agregar una clase. Funciona sin predicción. */
export interface CandidatosAgregar {
  version: number;
  /** Paralelos de CursosYProfes sin ninguna clase. */
  sinHorario: Candidato[];
  /** Paralelos con clases a los que les faltan horas, de más a menos. */
  faltanHoras: Candidato[];
  prestacionSinHorario: Candidato[];
}

/**
 * Cuántos inscritos del paralelo pasarían a tener choque con una clase más en cada bloque
 * (`GET …/agregar/estimacion`, 13e2). **Ya viene dividido por R.**
 */
export interface EstimacionAgregar {
  version: number;
  replicas: number;
  paralelo: string;
  /** Tiene alguna clase en la grilla. */
  existente: boolean;
  /** Los bloques de la grilla donde no tiene clase. `null`: no se estima (sin clases o sin inscritos). */
  bloques: { bloque: number; alumnos: number }[] | null;
  /**
   * Las salas libres de cada bloque de la grilla donde no tiene clase, en orden, con `cabe` según la
   * matrícula que se mandó (13h). Va también con `bloques: null`.
   */
  salasLibres: { bloque: number; salas: SalaLibre[] }[];
  /** Por actividad (`CATEDRA`, `AYUDANTIA`, `TALLER`, `LABORATORIO`), quién la dictaría (13h). */
  profesorDeLaClase: Record<string, ProfesorDeLaClase>;
}

/** El profesor de la clase que se agrega y, en cada bloque donde tiene alguno, sus impedimentos. */
export interface ProfesorDeLaClase {
  profesores: string[];
  conflictos: { bloque: number; conflictos: Conflicto[] }[];
}

/** El semestre con la clase agregada (`POST …/agregar/simular`, 13e). **Ya viene dividido por R.** */
export interface SimulacionAgregar {
  version: number;
  paralelo: string;
  actividad: string;
  existente: boolean;
  antes: CifrasSimulacion;
  despues: CifrasSimulacion;
  /** La diferencia de alumnos con choque. */
  delta: number;
  deltaVentanas: number;
  deltaDesbalance: number;
  /** La diferencia de choques (13h). */
  deltaChoques: number;
  /** Desde 1: la sala con la que se simuló. */
  salaDestino: number;
}

/** De dónde sale el profesor de una actividad (13f): la regla antigua, la hoja o una corrección. */
export type OrigenProfesor = 'deducida' | 'hoja' | 'editada';

/** Quién dicta una actividad de un paralelo (`GET …/profesores`, V-10). */
export interface ActividadProfesor {
  /** El id del catálogo. */
  paralelo: string;
  actividad: string;
  profesores: string[];
  origen: OrigenProfesor;
}

/** Un caso dudoso de la tabla de profesores. `texto` es la frase de la API. */
export interface CasoDudoso {
  codigo: string;
  paralelo: string;
  actividad?: string;
  nombres?: string[];
  texto: string;
}

export interface ProfesoresEscenario {
  escenarioId: string;
  version: number;
  /** En el orden del motor. */
  actividades: ActividadProfesor[];
  dudosos: CasoDudoso[];
}

/**
 * La carga de un profesor (`GET …/profesores/carga`, V-19): bloques semanales por actividad. Nada
 * se divide por R. `horas` es `null` mientras el escenario no sabe cuántas horas vale un bloque.
 */
export interface FilaCarga {
  profesor: string;
  /** Vacía si no tiene. */
  sigla: string;
  tipo: 'PLANTA' | 'AGREGADO' | '';
  catedra: number;
  taller: number;
  laboratorio: number;
  bloques: number;
  /** Sin redondear. */
  horas: number | null;
  paralelos: string[];
}

export interface CargaProfesores {
  escenarioId: string;
  version: number;
  /** `null` si no se ha fijado: Ignacio no ha dado el valor (specs/carga-profesor, pregunta 1). */
  horasPorBloque: number | null;
  carga: FilaCarga[];
}

/** Lo que responde `PATCH …/configuracion`. */
export interface ConfiguracionGuardada {
  escenarioId: string;
  version: number;
  configuracion: Record<string, unknown>;
}

/** `GET …/exportar`: qué tablas hay y cuánto cambió desde la importación (specs/escenario-exportar). */
export interface Exportables {
  escenarioId: string;
  version: number;
  tablas: TablaExportable[];
  cambios: { celdas: number; marcasA3: number; excepciones: number };
}

export interface TablaExportable {
  tabla: string;
  /** El nombre de su hoja en el XLSX. */
  hoja: string;
  disponible: boolean;
  /** Por qué no se puede exportar ahora. */
  motivo: string | null;
}

/** Lo marcado en la lista lateral, como lo pide `POST …/exportar`. */
export interface SeleccionExportar {
  asignaturas: string[];
  profesores: string[];
  /** Columnas desde 1, como `Sala.columna`, o la sala A3. */
  salas: (number | 'A3')[];
  /** Solo las columnas que se tocaron: el resto lo decide la API. */
  campos: Record<string, boolean>;
  combinacion?: string[];
}

export interface PedidoExportar {
  tablas: string[];
  formato: 'xlsx' | 'csv';
  separador?: ',' | ';';
  seleccion: SeleccionExportar;
}
