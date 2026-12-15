/** Contrato de `/escenarios` (specs/escenario/SPEC.md). Solo lo que usan las pantallas. */
import { Aviso, Informe } from '../importar/informe';

export interface Entrada {
  /** Id completo, por ejemplo `IER010-100`. Se muestra así: no se recorta ni se interpreta. */
  paralelo: string;
  /** 0 a 34: 7 por día, desde el lunes. */
  bloque: number;
  actividad: string;
  profesor: string;
  /** El texto de la celda. El nombre de la sala está en `Sala`. */
  sala: string;
  /** Índices desde 0. */
  fila: number;
  columna: number;
  replica: boolean;
}

/** Una celda que no entra en la semana: no está en las listas del semestre, o es una reserva. */
export interface Excluida {
  paralelo: string;
  texto: string;
  curso: string;
  bloque: number;
  fila: number;
  columna: number;
  motivo: string;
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

export interface Falla {
  /** El `codigo` de la API, o vacío si la falla no viene de ella. */
  codigo: string;
  mensaje: string;
}

export type Respuesta<T> = { ok: true; valor: T } | { ok: false; falla: Falla };
