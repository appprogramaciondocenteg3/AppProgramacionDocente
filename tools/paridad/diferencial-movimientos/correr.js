"use strict";
// Comparador diferencial de movimientos (revisión de la Sesión 10). Lee escenarios de
// stdin, arma cada uno en PF_Todo.gs (catálogo → fotografía → estado → recursos →
// contexto) y corre sus llamadas. La salida va marcada: NaN, -0, ±Infinity y undefined
// no se pierden y los objetos van como listas de pares (orden de claves).
const raiz = require("path").resolve(process.argv[2]);
const m = require(raiz + "/tools/paridad/cargar-legacy.js").cargarMotor();

function dec(x) {
  if (x === null || typeof x !== "object") return x;
  if (Array.isArray(x)) return x.map(dec);
  if ("$n" in x) return x.$n === "-0" ? -0 : Number(x.$n);
  if ("$u" in x) return undefined;
  if ("$o" in x) { const o = {}; for (const [k, v] of x.$o) o[k] = dec(v); return o; }
  throw new Error("marca desconocida");
}
function enc(x) {
  if (x === undefined) return { $u: 1 };
  if (typeof x === "number") {
    if (Number.isNaN(x)) return { $n: "NaN" };
    if (x === Infinity) return { $n: "Infinity" };
    if (x === -Infinity) return { $n: "-Infinity" };
    if (Object.is(x, -0)) return { $n: "-0" };
    return { $f: x };
  }
  if (x === null || typeof x !== "object") return x;
  if (Array.isArray(x)) return Array.from(x, enc);
  return { $o: Object.keys(x).map(k => [k, enc(x[k])]) };
}

function escenario(e) {
  const cfg = m.pfConfigPorDefecto();
  Object.assign(cfg, dec(e.extra));
  const cat = m.pfConstruirCatalogo_(e.H, cfg);
  const foto = m.pfConstruirFotografia_(m.pfCursosPorAlumno_(e.P, cat, cfg), cat, cfg).fotografia;
  const est = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, cfg.ventanaIdeal);
  const rec = m.pfRecursos_(e.H, cat);
  return { cfg, cat, foto, est, rec, ctx: m.pfContexto_(cat, foto, cfg, rec) };
}

// Cadena de movimientos: aplica, deja la fotografía reubicada y los bloques nuevos, y
// vuelve a armar el contexto (recursos sin rearmar: no influyen en el estado).
function cadena(s, pasos) {
  let cat = s.cat, foto = s.foto, est = s.est;
  const salida = [];
  for (const [p, desde, hasta, reubicar] of pasos) {
    const ctx = m.pfContexto_(cat, foto, s.cfg, s.rec);
    const r = m.pfAplicarMovimiento_(est, ctx, p, desde, hasta, { reubicar });
    foto = foto.slice();
    for (const x of r.reubicaciones) foto[x.alumno] = x.paralelos;
    cat = Object.assign({}, cat, { bloquesPorParalelo: r.bloquesPorParalelo });
    est = r.estado;
    const recalculo = m.pfEstadoDesdeFotografia_(foto, cat.bloquesPorParalelo, s.cfg.ventanaIdeal);
    salida.push({ resumen: r.resumen, estado: est, recalculo });
  }
  return salida;
}

function llamar(s, c) {
  const a = dec(c);
  const [fn] = a;
  const ctx = s.ctx, est = s.est;
  switch (fn) {
    case "sug": return m.pfSugerencias_(est, ctx, a[1], a[2], a[3], a[4]);
    case "mejor": return m.pfMejorDestino_(est, ctx, a[1], a[2]);
    case "aplicar": return m.pfAplicarMovimiento_(est, ctx, a[1], a[2], a[3], a[4]);
    case "choques": return m.pfChoquesDelParalelo_(ctx, a[1]);
    case "confPar": return m.pfConflictosDelParalelo_(ctx, a[1], a[2]);
    case "porBloque": return m.pfChoquesPorBloque_(ctx, a[1]);
    case "confBloque": return m.pfConflictosDelBloque_(ctx, a[1], a[2], a[3]);
    case "bloquesDel": return m.pfBloquesDelParalelo_(ctx, a[1], a[2], a[3] ? m.pfChoquesPorBloque_(ctx, a[1]) : a[4]);
    case "cambios": {
      const mov = m.pfAplicarMovimiento_(est, ctx, a[1], a[2], a[3]);
      const foto = a[4] === "vacio" ? {} : a[4] === "nulo" ? null : s.cat.bloquesPorParalelo;
      return m.pfCambiosDesdeFoto_(foto, mov.bloquesPorParalelo);
    }
    case "resumenTras": {
      const c2 = Object.assign({}, ctx, { estado: est, replicas: a[5], busquedaLocal: a[6] });
      return m.pfResumenTrasMovimiento_(c2, a[1], a[2], a[3], a[4]);
    }
    case "cadena": return cadena(s, a[1]);
    default: throw new Error("llamada desconocida " + fn);
  }
}

let entrada = "";
process.stdin.on("data", d => (entrada += d));
process.stdin.on("end", () => {
  const escenarios = JSON.parse(entrada);
  const salida = escenarios.map(e => {
    const s = escenario(e);
    const base = { bpp: enc(s.cat.bloquesPorParalelo), foto: enc(s.foto), est: enc(s.est),
                   indice: enc(s.ctx.indice), ocupacion: enc(s.ctx.ocupacion) };
    const antes = JSON.stringify([enc(s.est), enc(s.ctx.ocupacion), enc(s.cat.bloquesPorParalelo)]);
    const res = e.llamadas.map(c => {
      try { return { ok: enc(llamar(s, c)) }; } catch (err) { return { err: err.constructor.name + ": " + err.message }; }
    });
    const mut = JSON.stringify([enc(s.est), enc(s.ctx.ocupacion), enc(s.cat.bloquesPorParalelo)]) !== antes;
    return { base, res, mut };
  });
  process.stdout.write(JSON.stringify(salida));
});
