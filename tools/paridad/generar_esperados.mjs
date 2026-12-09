// Genera los resultados esperados del código antiguo y comprueba que el motor de referencia es fiable.
// Uso: node tools/paridad/generar_esperados.mjs
// Termina con código 0 solo si todas las comprobaciones pasan. Ver tools/paridad/README.md.
import { cargarLegacy, RUTA_PF_TODO } from "./legacy.mjs";

let fallas = 0;
function informar(nombre, ok, detalle = "") {
  console.log(`${ok ? "OK        " : "DIFERENCIA"} ${nombre}${detalle ? " — " + detalle : ""}`);
  if (!ok) fallas++;
}

const legacy = cargarLegacy();
console.log(`Motor de referencia: ${RUTA_PF_TODO} (leído y evaluado sin modificar)\n`);

// G-01: mulberry32(12345), tres primeros valores (HANDOFF v2, «Pruebas doradas»).
const G01 = [0.9797282677609473, 0.3067522644996643, 0.484205421525985];
const rnd = legacy.pfRandom_(12345);
const obtenidos = [rnd(), rnd(), rnd()];
informar("G-01 mulberry32(12345)", JSON.stringify(obtenidos) === JSON.stringify(G01), obtenidos.join(", "));

// runTestsPF: la batería del código antiguo debe pasar completa (V-17: 293 comprobaciones).
const salida = String(legacy.runTestsPF());
const ultima = salida.trim().split("\n").pop();
const lineasFalla = salida.split("\n").filter((l) => l.startsWith("FALLA"));
informar("runTestsPF", /^TODO OK \(\d+ comprobaciones\)$/.test(ultima) && lineasFalla.length === 0, ultima);
for (const l of lineasFalla) console.log("   " + l);

console.log(fallas ? `\n${fallas} comprobación(es) con diferencias.` : "\nTodo calza.");
process.exit(fallas ? 1 : 0);
