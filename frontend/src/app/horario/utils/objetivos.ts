import { ChoquesPares, Diagnosticos, Entrada, Reparto } from '../../escenario/interfaces/escenario';
import { Destino, diferencia } from './destinos';

export const objetivos = {
  choques: 'Reducir alumnos con choque',
  ventanas: 'Reducir ventanas',
  equilibrio: 'Equilibrar paralelos',
  docente: 'Respetar disponibilidad docente',
};
export type Objetivo = keyof typeof objetivos;

export function cambio(d: Destino, o: Objetivo) {
  switch (o) {
    case 'choques':
      return diferencia(d);
    case 'ventanas':
      return d.verificado?.deltaVentanas ?? null;
    case 'equilibrio':
      return d.verificado?.deltaDesbalance ?? null;
    case 'docente':
      return d.avisos.length ? 1 : 0;
  }
}
export function ordenar(destinos: Destino[], o: Objetivo) {
  const verificados = destinos.some((d) => d.verificado);
  const aviso = (d: Destino) => Number(d.sinCupo || !!d.avisos.length);
  return destinos
    .filter((d) => d.tipo === 'libre')
    .sort(
      (a, b) =>
        Number(!!a.excepcion) - Number(!!b.excepcion) ||
        (o === 'docente' ? Number(!!a.avisos.length) - Number(!!b.avisos.length) : 0) ||
        aviso(a) - aviso(b) ||
        (verificados
          ? (cambio(a, o) ?? Infinity) - (cambio(b, o) ?? Infinity) || diferencia(a) - diferencia(b)
          : 0),
    );
}

export interface CandidatoMover {
  clase: Entrada;
  motivo: string;
  valor: number;
  unidad: string;
  multiple: boolean;
}
export function buscarClases(
  entradas: Entrada[],
  objetivo: Objetivo,
  pares: ChoquesPares | null,
  diag: Diagnosticos | null,
  repartos: Reparto[],
) {
  const clases = entradas.filter((e) => !e.replica && !/-XX$/i.test(e.paralelo));
  const lista = new Map<string, CandidatoMover>();
  function agregar(
    clase: Entrada,
    motivo: string,
    valor: number,
    unidad: string,
    multiple = false,
  ) {
    const key = clase.paralelo + '|' + clase.bloque;
    const previo = lista.get(key);
    if (
      !previo ||
      Number(multiple) < Number(previo.multiple) ||
      (previo.multiple === multiple && previo.valor < valor)
    )
      lista.set(key, { clase, motivo, valor, unidad, multiple });
  }
  if (objetivo === 'choques' && pares) {
    for (const par of pares.pares) {
      if (par.servicio) continue;
      for (const b of par.bloques) {
        if (!b.alumnos) continue;
        for (const e of clases)
          if (e.bloque === b.idBloque && (e.paralelo === par.a || e.paralelo === par.b)) {
            agregar(
              e,
              'Coincide con ' +
                (e.paralelo === par.a ? par.b : par.a) +
                (par.bloques.length > 1 ? ' en varios bloques. Mover uno no basta.' : ''),
              b.alumnos / pares.replicas,
              'con choque',
              par.bloques.length > 1,
            );
          }
      }
    }
  } else if (objetivo === 'docente' && diag) {
    for (const p of diag.profesores)
      for (const [grupos, razon] of [
        [p.noDisp, 'sin disponibilidad'],
        [p.dobles, 'con clases simultáneas'],
      ] as const) {
        for (const g of grupos)
          for (const c of g.clases) {
            const e = clases.find((x) => x.paralelo === c.paralelo && x.bloque === g.id);
            if (e) agregar(e, p.nombre + ' · ' + razon, 1, 'conflicto docente');
          }
      }
  } else if (objetivo === 'ventanas' || objetivo === 'equilibrio') {
    for (const r of repartos) {
      const minimo = Math.min(...r.filas.map((f) => f.alumnos));
      for (const f of r.filas) {
        const ventanas = objetivo === 'ventanas';
        const valor = ventanas ? f.ventanas : f.alumnos - minimo;
        if (!(valor > 0) || !f.alumnos) continue;
        for (const e of clases)
          if (e.paralelo === f.paralelo)
            agregar(
              e,
              ventanas
                ? 'Promedio semanal de este paralelo'
                : 'Respecto del paralelo con menos alumnos',
              valor,
              ventanas ? 'ventanas por alumno' : 'alumnos de diferencia',
            );
      }
    }
  }
  return [...lista.values()].sort(
    (a, b) =>
      Number(a.multiple) - Number(b.multiple) ||
      b.valor - a.valor ||
      a.clase.bloque - b.clase.bloque,
  );
}
