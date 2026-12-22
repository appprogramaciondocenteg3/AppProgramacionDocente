import { HttpClient, HttpErrorResponse, HttpResponse } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { Observable, catchError, from, map } from 'rxjs';
import {
  Escenario,
  Exportables,
  PedidoExportar,
  Respuesta,
} from '../../escenario/interfaces/escenario';
import { RESPUESTA_INESPERADA, leerFalla } from '../../escenario/utils/falla';
import { responder } from '../../escenario/utils/responder';
import { API_URL } from '../../shared/api-url';
import { nombreDeArchivo, versionDeArchivo } from '../utils/exportar';

export interface Archivo {
  nombre: string;
  /** La del horario que trae, según su nombre. */
  version: number;
  contenido: Blob;
}

/**
 * Las dos rutas de exportar (specs/interfaz-exportar). Solo leen: no cambian la versión del
 * escenario. Lo provee la página del horario; nunca lanza, como `EscenarioService`.
 */
@Injectable()
export class ExportarService {
  private readonly http = inject(HttpClient);
  private readonly apiUrl = inject(API_URL);

  /** Las columnas de la tabla de horarios que se tocaron: duran lo que la visita a la página. */
  readonly campos = signal<Readonly<Record<string, boolean>>>({});

  /** Qué se puede exportar ahora y cuánto cambió desde la importación. */
  exportables(id: string): Observable<Respuesta<Exportables>> {
    return responder(this.http.get<unknown>(this.url(id)), sonExportables);
  }

  archivo({ escenarioId }: Escenario, pedido: PedidoExportar): Observable<Respuesta<Archivo>> {
    return this.http
      .post(this.url(escenarioId), pedido, { observe: 'response', responseType: 'blob' })
      .pipe(
        map((r: HttpResponse<Blob>): Respuesta<Archivo> => {
          const nombre = nombreDeArchivo(r.headers.get('Content-Disposition'));
          const version = versionDeArchivo(nombre);
          // Un 200 sin el nombre que pone la API no es el archivo (la página de un proxy, por ejemplo).
          if (!nombre || version === null || !r.body)
            return { ok: false, falla: { codigo: '', mensaje: RESPUESTA_INESPERADA } };
          return { ok: true, valor: { nombre, version, contenido: r.body } };
        }),
        catchError((e: HttpErrorResponse) =>
          from(conCuerpoLeido(e)).pipe(
            map((leido): Respuesta<Archivo> => ({ ok: false, falla: leerFalla(leido) })),
          ),
        ),
      );
  }

  /** Lo entrega al navegador, que lo guarda en las descargas. */
  guardar({ nombre, contenido }: Archivo): void {
    const url = URL.createObjectURL(contenido);
    const enlace = document.createElement('a');
    enlace.href = url;
    enlace.download = nombre;
    enlace.click();
    setTimeout(() => URL.revokeObjectURL(url), 10_000); // después de que la descarga partió
  }

  private url(id: string): string {
    return `${this.apiUrl}/escenarios/${encodeURIComponent(id)}/exportar`;
  }
}

/** Si se pide un archivo, el error de la API también llega como `Blob`: se lee para ver su mensaje. */
async function conCuerpoLeido(e: HttpErrorResponse): Promise<HttpErrorResponse> {
  if (!(e.error instanceof Blob)) return e;
  let error: unknown = null;
  try {
    error = JSON.parse(await e.error.text());
  } catch {
    // no es de la API (un proxy): queda sin cuerpo
  }
  return new HttpErrorResponse({ error, status: e.status, statusText: e.statusText });
}

function sonExportables(cuerpo: unknown): cuerpo is Exportables {
  const e = cuerpo as Partial<Exportables> | null;
  return (
    typeof e?.version === 'number' &&
    Array.isArray(e.tablas) &&
    typeof e.cambios?.celdas === 'number' &&
    typeof e.cambios.marcasA3 === 'number' &&
    typeof e.cambios.excepciones === 'number'
  );
}
