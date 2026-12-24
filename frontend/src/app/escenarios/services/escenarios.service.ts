import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map, tap } from 'rxjs';
import { Respuesta } from '../../escenario/interfaces/escenario';
import { EscenarioService } from '../../escenario/services/escenario.service';
import { responder } from '../../escenario/utils/responder';
import { API_URL } from '../../shared/api-url';
import {
  Accion,
  Archivado,
  EscenarioResumen,
  ListaDeEscenarios,
  Quitada,
} from '../interfaces/escenarios';

/** El escenario ya no está guardado, aunque la respuesta sea un error. */
const YA_NO_ESTA = new Set(['escenario_no_encontrado', 'accion_sin_registro']);

/**
 * Listar, archivar, borrar y quitar (specs/interfaz-escenarios). Nunca lanzan. Borrar y quitar mandan
 * `confirmar=true`: se llaman solo después de que la persona confirme.
 */
@Injectable({ providedIn: 'root' })
export class EscenariosService {
  private readonly http = inject(HttpClient);
  private readonly api = inject(API_URL);
  private readonly escenario = inject(EscenarioService);

  listar(): Observable<Respuesta<ListaDeEscenarios>> {
    return responder(this.http.get<unknown>(`${this.api}/escenarios`), esLista);
  }

  /** Con la versión de la lista: si alguien lo cambió después, 409 y no se borra. */
  borrar({ escenarioId, version }: EscenarioResumen): Observable<Respuesta<null>> {
    const url = `${this.api}/escenarios/${encodeURIComponent(escenarioId)}`;
    const params = { version, confirmar: true };
    return responder(this.http.delete<unknown>(url, { params }), esNada).pipe(
      tap((r) => {
        if (r.ok || YA_NO_ESTA.has(r.falla.codigo)) this.escenario.olvidar(escenarioId);
      }),
    );
  }

  archivar(
    { escenarioId, version }: EscenarioResumen,
    periodo: string,
  ): Observable<Respuesta<Archivado>> {
    const pedido = this.http.post<unknown>(`${this.api}/historico/cargas`, {
      escenarioId,
      version,
      periodo,
    });
    return responder(pedido, esArchivado).pipe(
      tap((r) => {
        if (!r.ok && r.falla.codigo === 'escenario_no_encontrado')
          this.escenario.olvidar(escenarioId);
      }),
    );
  }

  quitar(carga: number): Observable<Respuesta<Quitada>> {
    const url = `${this.api}/historico/cargas/${carga}`;
    return responder(this.http.delete<unknown>(url, { params: { confirmar: true } }), esQuitada);
  }

  acciones(): Observable<Respuesta<Accion[]>> {
    return responder(this.http.get<unknown>(`${this.api}/acciones`), sonAcciones).pipe(
      map((r) => (r.ok ? { ok: true, valor: r.valor.acciones } : r)),
    );
  }
}

/** El 204 llega sin cuerpo. */
function esNada(cuerpo: unknown): cuerpo is null {
  return cuerpo === null;
}

function esLista(cuerpo: unknown): cuerpo is ListaDeEscenarios {
  const l = cuerpo as Partial<ListaDeEscenarios> | null;
  return (
    typeof l?.ilegibles === 'number' &&
    Array.isArray(l.escenarios) &&
    l.escenarios.every(
      (e) =>
        typeof e?.escenarioId === 'string' &&
        typeof e.version === 'number' &&
        typeof e.conPrediccion === 'boolean' &&
        (e.archivado === null || Array.isArray(e.archivado)),
    )
  );
}

function esArchivado(cuerpo: unknown): cuerpo is Archivado {
  const a = cuerpo as Partial<Archivado> | null;
  return (
    typeof a?.periodo === 'string' &&
    typeof a.conPrediccion === 'boolean' &&
    (a.reemplaza === null || typeof a.reemplaza === 'number')
  );
}

function esQuitada(cuerpo: unknown): cuerpo is Quitada {
  const q = cuerpo as Partial<Quitada> | null;
  return typeof q?.periodo === 'string' && typeof q.eraVigente === 'boolean';
}

function sonAcciones(cuerpo: unknown): cuerpo is { acciones: Accion[] } {
  const acciones = (cuerpo as { acciones?: Partial<Accion>[] } | null)?.acciones;
  return (
    Array.isArray(acciones) &&
    acciones.every((a) => typeof a?.persona === 'string' && typeof a.accion === 'string')
  );
}
