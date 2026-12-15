import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of } from 'rxjs';
import { API_URL } from '../api-url';
import { Informe, Resultado, Resumen } from './informe';

const RESPUESTA_INESPERADA =
  'El servidor respondió algo que esta pantalla no reconoce. Avisa al equipo de la app.';

/** Sube la planilla a `POST /importar` y traduce cada respuesta HTTP a un `Resultado`. */
@Injectable({ providedIn: 'root' })
export class ImportarService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  importar(archivo: File): Observable<Resultado> {
    const formulario = new FormData();
    formulario.append('archivo', archivo);
    return this.http.post<unknown>(`${this.apiUrl}/importar`, formulario).pipe(
      map(leerCarga),
      catchError((e: HttpErrorResponse) => of(leerError(e))),
    );
  }
}

function leerCarga(cuerpo: unknown): Resultado {
  const informe = informeDe(cuerpo);
  const resumen = (cuerpo as { resumen?: Resumen } | null)?.resumen;
  return informe && resumen
    ? { tipo: 'cargada', informe, resumen }
    : { tipo: 'falla', mensaje: RESPUESTA_INESPERADA };
}

function leerError(e: HttpErrorResponse): Resultado {
  const informe = informeDe(e.error);
  if (e.status === 413) {
    // Un proxy puede cortar la subida antes que la API: entonces no hay informe.
    return {
      tipo: 'muy-grande',
      errores: informe?.errores.length
        ? informe.errores
        : [{ hoja: '', mensaje: 'El servidor no acepta un archivo de este tamaño.' }],
    };
  }
  if (e.status === 422 && informe) {
    return { tipo: 'detenida', informe };
  }
  if (e.status === 0) {
    return {
      tipo: 'falla',
      mensaje:
        'No se pudo enviar el archivo. Revisa la conexión y, si cambiaste el archivo después de elegirlo, elígelo otra vez.',
    };
  }
  if (e.status >= 500) {
    return {
      tipo: 'falla',
      mensaje: `El servidor no está disponible o falló (error ${e.status}). Espera un momento e importa de nuevo.`,
    };
  }
  return { tipo: 'falla', mensaje: RESPUESTA_INESPERADA };
}

/** El informe, si la respuesta lo trae. FastAPI y los proxies tienen errores con otra forma. */
function informeDe(cuerpo: unknown): Informe | null {
  const informe = (cuerpo as { informe?: Partial<Informe> } | null)?.informe;
  const completo =
    !!informe &&
    [informe.errores, informe.avisos, informe.hojas, informe.hojasNoLeidas].every(Array.isArray);
  return completo ? (informe as Informe) : null;
}
