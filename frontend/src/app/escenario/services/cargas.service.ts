import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import { Carga } from '../interfaces/carga';
import { Respuesta } from '../interfaces/escenario';
import { responder } from '../utils/responder';

/** Lo archivado en el histórico, solo para administradores. Lo leen Consultas y Escenarios. */
@Injectable({ providedIn: 'root' })
export class CargasService {
  private readonly http = inject(HttpClient);
  private readonly url = `${inject(API_URL)}/historico/cargas`;

  /** Todas, también las reemplazadas: por periodo, la más nueva primero. */
  listar(): Observable<Respuesta<Carga[]>> {
    return responder(this.http.get<unknown>(this.url), sonCargas).pipe(
      map((r) => (r.ok ? { ok: true, valor: r.valor.cargas } : r)),
    );
  }
}

function sonCargas(cuerpo: unknown): cuerpo is { cargas: Carga[] } {
  const cargas = (cuerpo as { cargas?: Partial<Carga>[] } | null)?.cargas;
  return (
    Array.isArray(cargas) &&
    cargas.every(
      (c) =>
        typeof c?.carga === 'number' &&
        typeof c.periodo === 'string' &&
        typeof c.vigente === 'boolean' &&
        typeof c.escenarioId === 'string' &&
        typeof c.version === 'number',
    )
  );
}
