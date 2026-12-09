// Forma de los datos que entrega la API (backend/app/http/escenarios.py).
// Unidades: `resumen` ya viene por semestre; `inscritos` y los deltas de un movimiento vienen en
// alumnos simulados y la interfaz los divide por `replicas` (R).

export interface BloqueVista {
  id: number; // 0–34: día·7 + bloque
  etiqueta: string; // «Lu 1 - 2»
  protegido: boolean; // clave protegida de la Escuela (R-MOV-04)
}

export interface SalaVista {
  nombre: string;
  capacidad: number | null;
  genesis: boolean;
  replicaDe: string | null;
}

export interface ClaseVista {
  paralelo: string;
  bloque: number;
  sala: string;
  actividad: string;
  profesores: string;
  pideA3: boolean;
  replica: boolean; // anotación en la sala réplica: no es otra clase
  excluida: boolean; // fuera de la simulación por los filtros del semestre (R-CAT-02)
}

export interface ParaleloVista {
  paralelo: string;
  asignatura: string;
  bloques: number[];
  inscritos: number; // alumnos simulados
  externo: boolean; // curso de servicio: no se sugiere moverlo
}

export interface AsignaturaVista {
  clave: string;
  nombre: string;
  semestre: number | null;
}

export interface ParChoque {
  a: string;
  b: string;
  alumnos: number;
}

export interface Resumen {
  replicas: number;
  alumnos: number;
  alumnosConChoque: number;
  porcentajeConChoque: number;
  choques: number;
  ventanasPorAlumno: number;
  desbalance: number;
  asignaturasConVarios: number;
  choquesTop: ParChoque[];
}

export interface Vista {
  escenarioId: string;
  version: number;
  replicas: number;
  bloques: BloqueVista[];
  salas: SalaVista[];
  clases: ClaseVista[];
  paralelos: ParaleloVista[];
  asignaturas: AsignaturaVista[];
  resumen: Resumen;
}

export interface Problema {
  archivo: string;
  fila: number | null;
  columna: string | null;
  motivo: string;
  gravedad: 'bloquea' | 'rechaza fila' | 'aviso';
}

export interface ResultadoImportacion {
  escenarioId: string | null;
  version: number | null;
  informe: Problema[];
}

/** Deltas de mover una clase (en alumnos simulados) y sus avisos. */
export interface ResumenMovimiento {
  paralelo: string;
  desde: string;
  hacia: string;
  idDesde: number;
  idHasta: number;
  alumnosEnParalelo: number;
  alumnosQueCambian: number;
  deltaChoques: number;
  deltaVentanaCruda: number;
  deltaAlumnosConChoque: number;
  reubicados: number;
  salenDelParalelo: number;
  conflictos: string[];
}

export interface SalaLibre {
  nombre: string;
  capacidad: number | null;
  genesis: boolean;
  misma: boolean; // es la sala donde está hoy la clase
  cabe: boolean;
}

export interface Evaluacion {
  resumen: ResumenMovimiento;
  salas: SalaLibre[];
  estudiantes: number | null;
}

export interface PedidoMovimiento {
  paralelo: string;
  bloqueDesde: number;
  bloqueHasta: number;
  sala: string;
  version: number;
}

export interface ResultadoAplicacion {
  escenario: Vista;
  alumnosQueCambian: number; // alumnos simulados
  deltaAlumnosConChoque: number; // por semestre
  notaReplica: string;
}

/** Error de la API con su mensaje para mostrar. */
export class ErrorApi extends Error {
  constructor(
    readonly estado: number,
    readonly detalle: string,
  ) {
    super(detalle);
  }
}
