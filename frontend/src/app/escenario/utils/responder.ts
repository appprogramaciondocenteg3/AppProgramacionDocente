import { HttpErrorResponse } from '@angular/common/http';
import { Observable, catchError, map, of } from 'rxjs';
import { Edicion, Escenario, Respuesta } from '../interfaces/escenario';
import { RESPUESTA_INESPERADA, leerFalla } from './falla';

/** El resultado de un pedido, que nunca lanza: una falla, o una respuesta con otra forma, es un resultado. */
export function responder<T>(
  pedido: Observable<unknown>,
  esValido: (cuerpo: unknown) => cuerpo is T,
): Observable<Respuesta<T>> {
  return pedido.pipe(
    map((cuerpo): Respuesta<T> =>
      esValido(cuerpo)
        ? { ok: true, valor: cuerpo }
        : { ok: false, falla: { codigo: '', mensaje: RESPUESTA_INESPERADA } },
    ),
    catchError((e: HttpErrorResponse) => of<Respuesta<T>>({ ok: false, falla: leerFalla(e) })),
  );
}

export function esEscenario(cuerpo: unknown): cuerpo is Escenario {
  const e = cuerpo as Partial<Escenario> | null;
  return (
    typeof e?.version === 'number' &&
    [
      e.catalogo?.entradas,
      e.catalogo?.excluidas,
      e.salas,
      e.asignaturas,
      e.profesores,
      e.bloquesProtegidos,
      e.avisos,
      e.informe?.errores,
      e.informe?.avisos,
    ].every(Array.isArray) &&
    !!e.catalogo?.cursoParalelos &&
    esEdicion(e.edicion) &&
    (e.fotografia === null || Array.isArray(e.fotografia?.resumen?.choquesTop))
  );
}

export function esEdicion(valor: unknown): valor is Edicion {
  const e = valor as Partial<Edicion> | null | undefined;
  return Array.isArray(e?.pendientes) && typeof e.porDeshacer === 'number';
}
