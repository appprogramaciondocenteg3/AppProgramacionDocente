/** Lo que se está mandando desde Diagnósticos: mientras dura, no se manda otra cosa. */
export type Haciendo = 'aplicar' | 'deshacer';

/**
 * Lo que pasó con el último cambio: aplicado o deshecho (con el `texto` del pendiente), la falla
 * de la API (su `mensaje`), o que se perdió la respuesta y no se sabe si quedó.
 */
export type AvisoEdicion =
  | { tipo: 'aplicado' | 'deshecho'; texto: string }
  | { tipo: 'sinCambio' }
  | { tipo: 'falla'; accion: Haciendo; mensaje: string }
  | { tipo: 'incierto' };
