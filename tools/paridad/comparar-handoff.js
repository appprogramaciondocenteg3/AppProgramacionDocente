"use strict";
/**
 * Compara tools/paridad/esperados/*.json (salida del código antiguo) con las
 * cifras de HANDOFF §11 (handoff-11.js). Solo informa: no modifica nada.
 * Si algo difiere, manda el código; la diferencia se anota para el HANDOFF.
 *
 * Uso: node tools/paridad/comparar-handoff.js   (código de salida 1 si algo difiere)
 */
const fs = require("fs");
const path = require("path");
const cifras = require("./handoff-11");

const DIR = path.join(__dirname, "esperados");
const cache = {};
function resultado(id) {
  if (!cache[id]) cache[id] = JSON.parse(fs.readFileSync(path.join(DIR, id + ".json"), "utf8")).resultado;
  return cache[id];
}

/** Ruta con puntos; «*» aplica el resto de la ruta a cada elemento de una lista. */
function obtener(x, ruta) {
  if (!ruta) return x;
  const partes = ruta.split(".");
  for (let i = 0; i < partes.length; i++) {
    if (partes[i] === "*") {
      const resto = partes.slice(i + 1).join(".");
      return (x || []).map((e) => obtener(e, resto));
    }
    x = x == null ? undefined : x[partes[i]];
  }
  return x;
}

function iguales(a, b) {
  if (typeof a === "number" && typeof b === "number") return a === b || Math.abs(a - b) < 1e-9;
  if (Array.isArray(a) && Array.isArray(b)) return a.length === b.length && a.every((v, i) => iguales(v, b[i]));
  if (a && b && typeof a === "object" && typeof b === "object") {
    const ka = Object.keys(a).sort(), kb = Object.keys(b).sort();
    return iguales(ka, kb) && ka.every((k) => iguales(a[k], b[k]));
  }
  return a === b;
}

let difieren = 0;
const porCaso = {};
for (const [id, desc, ruta, esperado] of cifras) {
  const obtenido = obtener(resultado(id), ruta);
  const ok = iguales(obtenido, esperado);
  porCaso[id] = porCaso[id] || { ok: 0, total: 0 };
  porCaso[id].total++;
  if (ok) porCaso[id].ok++;
  else {
    difieren++;
    console.log("DIFIERE " + id + " · " + desc + "\n  §11:    " + JSON.stringify(esperado) +
      "\n  código: " + JSON.stringify(obtenido));
  }
}
for (const id of Object.keys(porCaso)) {
  const c = porCaso[id];
  console.log((c.ok === c.total ? "OK      " : "DIFIERE ") + id + "  " + c.ok + "/" + c.total + " cifras");
}
console.log(difieren === 0
  ? "Todas las cifras de §11 coinciden con el código (" + cifras.length + " comprobadas)."
  : difieren + " cifra(s) de §11 difieren del código. No se corrige nada: manda el código.");
process.exit(difieren === 0 ? 0 : 1);
