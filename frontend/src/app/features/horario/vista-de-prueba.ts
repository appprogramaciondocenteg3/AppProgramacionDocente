// Datos inventados para las pruebas del frontend y un puerto falso que los entrega.
import { Observable, of, throwError } from 'rxjs';

import {
  ErrorApi,
  Evaluacion,
  PedidoMovimiento,
  ResultadoAplicacion,
  ResultadoImportacion,
  ResumenMovimiento,
  Vista,
} from '../../core/modelo/escenario';
import { EscenariosPuerto } from '../../core/puertos/escenarios.puerto';

const ETIQUETAS = ['Lu', 'Ma', 'Mi', 'Ju', 'Vi'].flatMap((d) =>
  ['1 - 2', '3 - 4', '5 - 6', '7 - 8', '9 - 10', '11 - 12', '13 - 14'].map((t) => `${d} ${t}`));

export function vistaDePrueba(version = 1, alumnosConChoque = 2.5): Vista {
  return {
    escenarioId: 'e1',
    version,
    replicas: 20,
    bloques: ETIQUETAS.map((etiqueta, id) => ({ id, etiqueta, protegido: id === 24 })),
    salas: [{ nombre: 'S1', capacidad: 40, genesis: false, replicaDe: null }],
    clases: [
      { paralelo: 'AAA1001-01', bloque: 0, sala: 'S1', actividad: 'CATEDRA', profesores: 'ANA', pideA3: false,
        replica: false, excluida: false },
      { paralelo: 'AAA1001-01', bloque: 0, sala: 'S1-B', actividad: 'CATEDRA', profesores: 'ANA', pideA3: false,
        replica: true, excluida: false },
      { paralelo: 'BBB2001-01', bloque: 1, sala: 'S1', actividad: 'TALLER', profesores: '', pideA3: true,
        replica: false, excluida: false },
    ],
    paralelos: [
      { paralelo: 'AAA1001-01', asignatura: 'AAA1001', bloques: [0, 7], inscritos: 400, externo: false },
      { paralelo: 'BBB2001-01', asignatura: 'BBB2001', bloques: [1], inscritos: 100, externo: false },
    ],
    asignaturas: [
      { clave: 'AAA1001', nombre: 'Uno', semestre: 1 },
      { clave: 'BBB2001', nombre: 'Dos', semestre: 2 },
    ],
    resumen: { replicas: 20, alumnos: 25, alumnosConChoque, porcentajeConChoque: 10, choques: 3,
               ventanasPorAlumno: 0.5, desbalance: 1, asignaturasConVarios: 0, choquesTop: [] },
  };
}

export function sugerenciaDePrueba(idHasta: number, delta: number, conflictos: string[] = []): ResumenMovimiento {
  return { paralelo: 'AAA1001-01', desde: 'Lu 1 - 2', hacia: ETIQUETAS[idHasta], idDesde: 0, idHasta,
           alumnosEnParalelo: 400, alumnosQueCambian: 10, deltaChoques: delta, deltaVentanaCruda: -20,
           deltaAlumnosConChoque: delta, reubicados: 0, salenDelParalelo: 0, conflictos };
}

export class PuertoFalso extends EscenariosPuerto {
  version = 1;
  aplicados: PedidoMovimiento[] = [];
  conflictoDeVersion = false;

  importar(archivos: File[]): Observable<ResultadoImportacion> {
    return of(archivos.length
      ? { escenarioId: 'e1', version: 1, informe: [] }
      : { escenarioId: null, version: null,
          informe: [{ archivo: 'clases', fila: null, columna: null, motivo: 'Falta la tabla clases',
                      gravedad: 'bloquea' }] });
  }

  ver(): Observable<Vista> {
    return of(vistaDePrueba(this.version));
  }

  sugerencias(): Observable<ResumenMovimiento[]> {
    return of([sugerenciaDePrueba(2, -40), sugerenciaDePrueba(3, 20, ['ANA no está disponible en ese bloque'])]);
  }

  evaluar(_id: string, _p: string, _d: number, hasta: number): Observable<Evaluacion> {
    return of({ resumen: sugerenciaDePrueba(hasta, -40), estudiantes: 20, salas: [
      { nombre: 'S2', capacidad: 10, genesis: false, misma: false, cabe: false },
      { nombre: 'S1', capacidad: 40, genesis: false, misma: true, cabe: true },
    ] });
  }

  aplicar(_id: string, pedido: PedidoMovimiento): Observable<ResultadoAplicacion> {
    if (this.conflictoDeVersion) {
      this.version = 7;
      return throwError(() => new ErrorApi(409, 'El horario cambió desde que lo cargaste.'));
    }
    this.aplicados.push(pedido);
    this.version++;
    return of({ escenario: vistaDePrueba(this.version, 0.5), alumnosQueCambian: 40, deltaAlumnosConChoque: -2,
                notaReplica: ' + su réplica' });
  }

  urlExportar(id: string, formato: string): string {
    return `/escenarios/${id}/exportar?formato=${formato}`;
  }
}
