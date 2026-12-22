import { SeleccionExportar } from '../../escenario/interfaces/escenario';
import { Filtros } from './filtros';

/** Las tablas que dependen de lo marcado en la lista lateral. */
export const CON_SELECCION: ReadonlySet<string> = new Set(['horarios', 'semana']);

/** Qué trae cada tabla. Una que no está aquí se ofrece igual, con el nombre de su hoja. */
export const DESCRIPCIONES: Readonly<Record<string, string>> = {
  celdas: 'Las celdas que cambiaron desde la importación, con su antes y después.',
  marcasA3: 'Las marcas de sala A3 que hay que poner o quitar.',
  excepciones:
    'Las excepciones autorizadas, con su motivo. Quién las autorizó, solo si eres administrador.',
  estimacion: 'Los alumnos estimados de cada paralelo.',
  horarios: 'Los paralelos con sus horarios, por asignatura.',
  semana: 'Las clases por bloque y día.',
  resumen: 'El horario y la sala de cada paralelo, por tipo de clase.',
  ocupacionSalas: 'Qué hay en cada sala y bloque.',
  profesores: 'Quién dicta cada actividad, con lo corregido aquí.',
  configuracion: 'La configuración del escenario y su versión.',
};

/**
 * Las columnas de la tabla de horarios que se pueden elegir y si parten marcadas, como
 * `CAMPOS_POR_DEFECTO` del motor. Origen: PF_App.html › CAMPOS_TABLA, camposTabla y mostrarTabla
 */
export const CAMPOS: readonly { clave: string; nombre: string; marcado: boolean }[] = [
  { clave: 'NOM', nombre: 'Asignatura', marcado: true },
  { clave: 'AUD', nombre: 'Audiencias', marcado: true },
  { clave: 'CAT1', nombre: 'Cátedra 1', marcado: true },
  { clave: 'CAT2', nombre: 'Cátedra 2', marcado: true },
  { clave: 'TAL', nombre: 'Taller', marcado: true },
  { clave: 'AYU', nombre: 'Ayudantía', marcado: true },
  { clave: 'LAB', nombre: 'Laboratorio', marcado: false },
  { clave: 'PROF', nombre: 'Profesor', marcado: false },
  { clave: 'MAIL', nombre: 'Correo', marcado: false },
  { clave: 'SALA', nombre: 'Sala en cada horario', marcado: false },
  { clave: 'TIPOSALA', nombre: 'Tipo de sala en cada horario', marcado: false },
  { clave: 'UNA', nombre: 'Una sola tabla', marcado: false },
];

/** Lo marcado en la lista, como lo pide la API. Las salas de `Filtros` van desde 0. */
export function seleccionDe(
  { asignaturas, profesores, salas }: Filtros,
  campos: Readonly<Record<string, boolean>>,
  combinacion: string[],
): SeleccionExportar {
  return {
    asignaturas: [...asignaturas],
    profesores: [...profesores],
    salas: [...salas].map((s) => (s === 'A3' ? s : s + 1)),
    campos: { ...campos },
    ...(combinacion.length ? { combinacion } : {}),
  };
}

const cuantos = (n: number, uno: string, varios: string) =>
  n ? [`${n} ${n === 1 ? uno : varios}`] : [];

/** Lo marcado, en palabras: «12 asignaturas, 1 profesor». Vacío si no hay nada. */
export function textoSeleccion({ asignaturas, profesores, salas }: Filtros): string {
  return [
    ...cuantos(asignaturas.size, 'asignatura', 'asignaturas'),
    ...cuantos(profesores.size, 'profesor', 'profesores'),
    ...cuantos(salas.size, 'sala', 'salas'),
  ].join(', ');
}

/** El nombre que trae `Content-Disposition` (la API lo manda sin tildes ni comillas dentro). */
export function nombreDeArchivo(disposicion: string | null): string | null {
  return /filename="([^"\\/]+)"/.exec(disposicion ?? '')?.[1] ?? null;
}

/** La versión del horario exportado, que va en el nombre: «escenario-v7-celdas.csv». */
export function versionDeArchivo(nombre: string | null): number | null {
  const v = /^escenario-v(\d+)/.exec(nombre ?? '')?.[1];
  return v === undefined ? null : Number(v);
}
