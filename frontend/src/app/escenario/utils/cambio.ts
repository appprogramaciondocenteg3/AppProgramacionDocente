import { Observable, Subscription } from 'rxjs';
import { Edicion, Escenario, Falla, Respuesta } from '../interfaces/escenario';

/** Por qué hay que cargar el escenario de nuevo: lo cambió otra persona, o se perdió la respuesta. */
export type ConflictoCambio = 'version' | 'incierto';

/** Lo que respondió la API a un cambio, leído igual en todas las pantallas que cambian el horario. */
export type ResultadoCambio =
  | { tipo: 'bien'; escenario: Escenario }
  | { tipo: 'conflicto'; conflicto: ConflictoCambio }
  | { tipo: 'falla'; falla: Falla };

/**
 * Lee la respuesta de un cambio (A11): una versión vieja es «el horario cambió» y no pisa nada; sin
 * código no se sabe si el cambio quedó; lo demás es el error de la API, con su `mensaje`.
 */
export function leerCambio(r: Respuesta<Escenario>): ResultadoCambio {
  if (r.ok) return { tipo: 'bien', escenario: r.valor };
  if (r.falla.codigo === 'version_desactualizada')
    return { tipo: 'conflicto', conflicto: 'version' };
  if (!r.falla.codigo) return { tipo: 'conflicto', conflicto: 'incierto' };
  return { tipo: 'falla', falla: r.falla };
}

/**
 * Manda un cambio de `EdicionesService` y avisa lo que respondió. Si mientras tanto la pantalla pasó a
 * otro escenario (se cargó de nuevo, se abrió otro), la respuesta ya no se muestra. No se corta al
 * salir: el servidor lo aplica igual.
 */
export function enviarCambio(
  pedido: Observable<Respuesta<Escenario>>,
  vigente: () => Escenario | null,
  responder: (r: ResultadoCambio) => void,
): Subscription {
  const de = vigente();
  return pedido.subscribe((r) => {
    if (vigente() === de) responder(leerCambio(r));
  });
}

/**
 * Lo que dice un pendiente, para mostrarlo. En el cambio `profesores` el `texto` son los nombres que
 * se escriben en la planilla (como en la app antigua) y la frase va en `descripcion`.
 */
export function textoPendiente(p: Edicion['pendientes'][number]): string {
  return p.descripcion || p.texto;
}
