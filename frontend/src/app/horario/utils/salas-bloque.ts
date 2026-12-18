import {
  Diagnosticos,
  Entrada,
  Escenario,
  Sala,
  SalasLibres,
} from '../../escenario/interfaces/escenario';

export interface SalaDelBloque {
  sala: Sala;
  /** Si es una réplica, su sala real. */
  real: Sala | null;
  /** Las clases que la ocupan. De una réplica, `clase` es la de su sala real. */
  clases: { clase: Entrada; replica: boolean }[];
  reservada: boolean;
  /** Celdas que no entran en la semana, como vienen en la planilla. */
  textos: string[];
  /** Sin nada de lo anterior, lo que dice la API. `null` si no se aplica o todavía no se sabe. */
  libre: boolean | null;
}

/**
 * Qué hay en cada sala en un bloque, en el orden de la planilla. No decide si una sala está libre:
 * lo dice la API. Pero con el bloque en dos filas ella mira solo la primera, así que una clase o una
 * reserva que sí se conoce se muestra en vez de «Libre» (specs/escenario-consultas, pregunta 2).
 *
 * Origen: PF_App.html › pintarDetalleBloque
 */
export function salasDelBloque(
  { catalogo, salas }: Escenario,
  bloque: number,
  libres: SalasLibres | null,
  diagnosticos: Diagnosticos | null,
): SalaDelBloque[] {
  const reservas = (diagnosticos?.fuera.reservas ?? []).filter((r) => r.bloque === bloque);
  // Una reserva también puede venir entre las clases o las celdas excluidas.
  const esReserva = (x: { fila: number; columna: number }) =>
    reservas.some((r) => r.fila === x.fila && r.columna === x.columna);
  const real = (e: Entrada) =>
    catalogo.entradas.find((x) => !x.replica && x.fila === e.fila && x.columna === e.columnaReal) ??
    e;

  return salas.map((sala) => {
    const aqui = (x: { bloque: number; columna: number }) =>
      x.bloque === bloque && x.columna === sala.columna - 1;
    const clases = catalogo.entradas
      .filter((e) => aqui(e) && !esReserva(e))
      .map((e) => ({ clase: e.replica ? real(e) : e, replica: e.replica }));
    const textos = catalogo.excluidas.filter((x) => aqui(x) && !esReserva(x)).map((x) => x.texto);
    const reservada = reservas.some(aqui);
    const ocupada = clases.length > 0 || textos.length > 0 || reservada;
    return {
      sala,
      real:
        sala.replicaDe === null ? null : (salas.find((s) => s.columna === sala.replicaDe) ?? null),
      clases,
      reservada,
      textos,
      libre:
        ocupada || !libres || !diagnosticos
          ? null
          : libres.salas.some((s) => s.columna === sala.columna),
    };
  });
}
