import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, map, of, tap } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import { RESPUESTA_INESPERADA, errorDeLaApi } from '../../escenario/utils/falla';
import { Informe } from '../../escenario/interfaces/informe';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { Resultado, Resumen } from '../interfaces/importacion';

/** Sube la planilla a `POST /escenarios/importar`, que la guarda, y traduce cada respuesta HTTP a un `Resultado`. */
@Injectable({ providedIn: 'root' })
export class ImportarService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);
  private readonly escenario = inject(EscenarioService);

  importar(archivo: File): Observable<Resultado> {
    const formulario = new FormData();
    formulario.append('archivo', archivo);
    return this.http.post<unknown>(`${this.apiUrl}/escenarios/importar`, formulario).pipe(
      map(leerCarga),
      tap((r) => r.tipo === 'cargada' && this.escenario.ultimo.set(r.escenarioId)),
      catchError((e: HttpErrorResponse) => of(leerError(e))),
    );
  }
}

function leerCarga(cuerpo: unknown): Resultado {
  const informe = informeDe(cuerpo);
  const { resumen, escenarioId } = (cuerpo ?? {}) as { resumen?: Resumen; escenarioId?: string };
  return informe && resumen && escenarioId
    ? { tipo: 'cargada', informe, resumen, escenarioId }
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
  const deLaApi = errorDeLaApi(e); // por ejemplo, el servidor no tiene dónde guardar (503)
  if (deLaApi) return { tipo: 'falla', mensaje: deLaApi.mensaje };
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
