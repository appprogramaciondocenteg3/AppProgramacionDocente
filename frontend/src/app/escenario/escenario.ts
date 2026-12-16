/**
 * Contrato de `/escenarios` (specs/escenario y specs/escenario-consultas). Solo lo que usan las
 * pantallas.
 */
import { Aviso, Informe } from '../importar/informe';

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
}

/** Cifras por semestre: **ya vienen divididas por las réplicas**. Solo se les da formato. */
export interface ResumenFotografia {
  alumnos: number;
  alumnosConChoque: number;
  porcentajeConChoque: number;
  choques: number;
  ventanasPorAlumno: number;
  desbalance: number;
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
  avisos: Aviso[];
  /** El de la importación: qué filas y clases no se cargaron. */
  informe: Informe;
  /** `null` si todavía no se genera la predicción. */
  fotografia: Fotografia | null;
}

/** Lo que cambia en el escenario al generar la predicción. */
export type Prediccion = Pick<Escenario, 'escenarioId' | 'version' | 'avisos'> & {
  fotografia: Fotografia;
};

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
