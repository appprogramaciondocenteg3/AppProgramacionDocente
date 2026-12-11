"use strict";
// Comparador diferencial propio (segunda revisión, Sesión 8). Lee casos de stdin y
// escribe sus resultados marcados: NaN, -0, ±Infinity y undefined no se pierden,
// y los objetos van como lista de pares para comparar con orden de claves.
const raiz = process.argv[2];
const m = require(raiz + "/tools/paridad/cargar-legacy.js").cargarMotor();

function dec(x) {
  if (x === null || typeof x !== "object") return x;
  if (Array.isArray(x)) return x.map(dec);
  if ("$n" in x) return Number(x.$n === "-0" ? -0 : x.$n);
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
const CMP = {
  resta: (x, y) => x - y,
  peores: (x, y) => y.desviacion - x.desviacion || (x.curso < y.curso ? -1 : 1),
  bloques: (x, y) => x.idBloque - y.idBloque,
};
const FN = {
  armar_resumen: a => m.pfArmarResumen_(...a),
  choques_principales: a => m.pfChoquesPrincipales_(...a),
  filas_resumen: a => m.pfFilasResumen_(...a),
  distribucion_texto: a => m.pfDistribucionTexto_(...a),
  bloques_texto: a => m.pfBloquesTexto_(...a),
  texto_resumen: a => m.pfTextoResumen_(...a),
  texto_modo: a => m.pfTextoModo_(...a),
  etiqueta_bloque: a => m.pfEtiquetaBloque_(...a),
  ordenar_v8: a => a[0].slice().sort(CMP[a[1]]),
  cortar_lista_js: a => a[0].slice(0, a[1]),
};
let entrada = "";
process.stdin.on("data", d => (entrada += d));
process.stdin.on("end", () => {
  const casos = JSON.parse(entrada);
  const salida = casos.map(c => {
    const args = dec(c.args);
    const antes = JSON.stringify(enc(args));
    let r;
    try { r = { ok: enc(FN[c.fn](args)) }; } catch (e) { r = { err: e.constructor.name }; }
    r.mut = JSON.stringify(enc(args)) !== antes;
    return r;
  });
  process.stdout.write(JSON.stringify(salida));
});
