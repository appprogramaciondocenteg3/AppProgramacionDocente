import { HttpErrorResponse } from '@angular/common/http';
import { Falla } from '../interfaces/escenario';

export const RESPUESTA_INESPERADA =
  'El servidor respondió algo que esta pantalla no reconoce. Avisa al equipo de la app.';

/** El error `{codigo, mensaje}` de la API, si la respuesta lo trae. Un proxy responde otra cosa. */
export function errorDeLaApi(e: HttpErrorResponse): Falla | null {
  const cuerpo = e.error as Partial<Falla> | null;
  return typeof cuerpo?.codigo === 'string' && typeof cuerpo.mensaje === 'string'
    ? { codigo: cuerpo.codigo, mensaje: cuerpo.mensaje }
    : null;
}

export function leerFalla(e: HttpErrorResponse): Falla {
  const deLaApi = errorDeLaApi(e);
  if (deLaApi) return deLaApi;
  if (e.status === 0) {
    return {
      codigo: '',
      mensaje: 'No hay conexión con el servidor. Revisa la conexión e inténtalo de nuevo.',
    };
  }
  if (e.status >= 500) {
    return {
      codigo: '',
      mensaje: `El servidor no está disponible o falló (error ${e.status}). Espera un momento e inténtalo de nuevo.`,
    };
  }
  return { codigo: '', mensaje: RESPUESTA_INESPERADA };
}

/** Si se pide un archivo, el error de la API también llega como `Blob`: se lee para ver su mensaje. */
export async function conCuerpoLeido(e: HttpErrorResponse): Promise<HttpErrorResponse> {
  if (!(e.error instanceof Blob)) return e;
  let error: unknown = null;
  try {
    error = JSON.parse(await e.error.text());
  } catch {
    // no es de la API (un proxy): queda sin cuerpo
  }
  return new HttpErrorResponse({ error, status: e.status, statusText: e.statusText });
}
