import { Parametros, ParametrosEscritos } from '../../escenario/interfaces/escenario';

type ClaveNumero = {
  [K in keyof Parametros]: Parametros[K] extends number ? K : never;
}[keyof Parametros];

export interface Campo {
  clave: ClaveNumero;
  etiqueta: string;
  /** Cómo lo nombra la API al comienzo de sus errores: «Réplicas: debe ser…». */
  enErrores: string;
  ayuda?: string;
  /** Acepta decimales: cambia el teclado del celular, no lo que se puede escribir. */
  decimal?: boolean;
}

// Los textos son los de la ventana antigua (ParametrosPrediccion.gs › PARAMETROS_HTML).
export const REPLICAS: Campo = {
  clave: 'N_SIMULACIONES',
  etiqueta: 'Réplicas',
  enErrores: 'Réplicas',
};

export const AVANZADOS: Campo[] = [
  { clave: 'SEMILLA', etiqueta: 'Semilla', enErrores: 'Semilla' },
  {
    clave: 'MAX_CREDITOS',
    etiqueta: 'Tope de créditos por alumno',
    enErrores: 'Tope de créditos',
    decimal: true,
  },
  { clave: 'N_OPTATIVOS', etiqueta: 'Optativos máximos por alumno', enErrores: 'Optativos' },
  {
    clave: 'RUIDO_PROB',
    etiqueta: 'Ruido de aprobación (±)',
    enErrores: 'Ruido de aprobación',
    ayuda: 'Cuánto varía la probabilidad de aprobar cada asignatura en cada réplica.',
    decimal: true,
  },
  {
    clave: 'RUIDO_PRIORIDAD',
    etiqueta: 'Ruido de prioridad (±)',
    enErrores: 'Ruido de prioridad',
    ayuda: 'Cuánto varía el orden en que cada alumno elige sus ramos.',
    decimal: true,
  },
  {
    clave: 'PESO_PRERREQ',
    etiqueta: 'Peso por asignatura dependiente',
    enErrores: 'Peso por dependientes',
    ayuda: 'Cuánto adelanta un ramo cada asignatura que lo tiene de prerrequisito.',
    decimal: true,
  },
];

/** El id del campo de los alumnos nuevos de una carrera. Los demás usan su clave. */
export function idIngresos(carrera: string): string {
  return `INGRESOS-${carrera}`;
}

/** Sin separador de miles: la API leería «12.345» como 12,345. */
function escribir(n: number): string {
  return String(n).replace('.', ',');
}

/** Los parámetros de la API como se escriben en el formulario. */
export function aEscritos(p: Parametros): ParametrosEscritos {
  return {
    N_SIMULACIONES: escribir(p.N_SIMULACIONES),
    SEMILLA: escribir(p.SEMILLA),
    MAX_CREDITOS: escribir(p.MAX_CREDITOS),
    RUIDO_PROB: escribir(p.RUIDO_PROB),
    RUIDO_PRIORIDAD: escribir(p.RUIDO_PRIORIDAD),
    PESO_PRERREQ: escribir(p.PESO_PRERREQ),
    PROB_DEL_CURSO_REAL: p.PROB_DEL_CURSO_REAL,
    N_OPTATIVOS: escribir(p.N_OPTATIVOS),
    INGRESOS: Object.fromEntries(Object.entries(p.INGRESOS).map(([c, n]) => [c, escribir(n)])),
    PERIODO_IMPAR: p.PERIODO_IMPAR,
    RESTRINGIR_HOM_ADELANTO: p.RESTRINGIR_HOM_ADELANTO,
  };
}

/** El id del campo del que habla un error de la API, o `null` si no nombra ninguno. */
export function campoDelError(mensaje: string, carreras: string[]): string | null {
  const nombre = mensaje.split(':', 1)[0];
  const carrera = carreras.find((c) => nombre === `Ingresos ${c}`);
  if (carrera !== undefined) return idIngresos(carrera);
  return [REPLICAS, ...AVANZADOS].find((c) => c.enErrores === nombre)?.clave ?? null;
}
