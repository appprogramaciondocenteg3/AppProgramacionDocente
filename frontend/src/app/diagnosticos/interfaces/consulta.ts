import { Falla } from '../../escenario/interfaces/escenario';

/** Una consulta que se pide al elegir algo: mientras sale, cuando vuelve o si falla. */
export type Consulta<T> =
  { estado: 'cargando' } | { estado: 'listo'; valor: T } | { estado: 'falla'; falla: Falla };
