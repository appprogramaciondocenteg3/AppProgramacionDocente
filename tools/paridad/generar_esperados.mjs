// Genera los resultados esperados del código antiguo y comprueba que el motor de referencia es fiable.
// Uso: node tools/paridad/generar_esperados.mjs
// Termina con código 0 solo si todas las comprobaciones pasan. Ver tools/paridad/README.md.
import fs from "node:fs";
import path from "node:path";
import { aLegacy, cargarLegacy, deLegacy, RAIZ, RUTA_PF_TODO } from "./legacy.mjs";
import { calcular, construirGrilla, moverEnGrilla, sugerencias } from "./escenario.mjs";
import { esperadosDemo, esperadosEscenario, esperadosUnidades, esperadosVariantes } from "./esperados.mjs";

let fallas = 0;
function informar(nombre, ok, detalle = "") {
  console.log(`${ok ? "OK        " : "DIFERENCIA"} ${nombre}${detalle ? " — " + detalle : ""}`);
  if (!ok) fallas++;
}

/**
 * ¿`obtenido` calza con `esperado`? Solo se comparan las claves que trae `esperado` (el HANDOFF no
 * da todos los campos). `{aprox: "1.2222"}` exige que el número obtenido empiece con esos dígitos.
 * Devuelve la lista de diferencias, con su ruta.
 */
function diferencias(obtenido, esperado, ruta = "") {
  if (esperado && typeof esperado === "object" && !Array.isArray(esperado) && "aprox" in esperado) {
    return String(obtenido).startsWith(esperado.aprox) ? [] : [`${ruta}: ${JSON.stringify(obtenido)} (HANDOFF: ${esperado.aprox}…)`];
  }
  if (Array.isArray(esperado)) {
    if (!Array.isArray(obtenido) || obtenido.length !== esperado.length) {
      return [`${ruta}: ${JSON.stringify(obtenido)} (HANDOFF: ${JSON.stringify(esperado)})`];
    }
    return esperado.flatMap((e, i) => diferencias(obtenido[i], e, `${ruta}[${i}]`));
  }
  if (esperado && typeof esperado === "object") {
    if (!obtenido || typeof obtenido !== "object") return [`${ruta}: ${JSON.stringify(obtenido)} (HANDOFF: ${JSON.stringify(esperado)})`];
    return Object.keys(esperado).flatMap((k) => diferencias(obtenido[k], esperado[k], ruta ? `${ruta}.${k}` : k));
  }
  return obtenido === esperado ? [] : [`${ruta}: ${JSON.stringify(obtenido)} (HANDOFF: ${JSON.stringify(esperado)})`];
}

function comprobar(nombre, obtenido, esperado) {
  const d = diferencias(obtenido, esperado);
  informar(nombre, d.length === 0);
  for (const x of d) console.log("   " + x);
}

const legacy = cargarLegacy();
console.log(`Motor de referencia: ${RUTA_PF_TODO} (leído y evaluado sin modificar)\n`);

// ---------------------------------------------------------------------------------------------
// 1. El motor de referencia: G-01 y la batería runTestsPF.
// ---------------------------------------------------------------------------------------------
const G01 = [0.9797282677609473, 0.3067522644996643, 0.484205421525985];
const rnd = legacy.pfRandom_(12345);
const obtenidos = [rnd(), rnd(), rnd()];
informar("G-01 mulberry32(12345)", JSON.stringify(obtenidos) === JSON.stringify(G01), obtenidos.join(", "));

const salida = String(legacy.runTestsPF());
const ultima = salida.trim().split("\n").pop();
const lineasFalla = salida.split("\n").filter((l) => l.startsWith("FALLA"));
informar("runTestsPF", /^TODO OK \(\d+ comprobaciones\)$/.test(ultima) && lineasFalla.length === 0, ultima);
for (const l of lineasFalla) console.log("   " + l);

// ---------------------------------------------------------------------------------------------
// 2. Escenario B reconstruido: el código antiguo debe dar los resultados de las pruebas doradas.
//    Si algo no calza, el error está en la reconstrucción: no se ajustan los valores del HANDOFF.
// ---------------------------------------------------------------------------------------------
console.log("\nEscenario B (fixtures/escenario-prueba-B.json) contra HANDOFF v2, «Pruebas doradas»:");
const rutaB = path.join(RAIZ, "fixtures", "escenario-prueba-B.json");
const escB = JSON.parse(fs.readFileSync(rutaB, "utf8"));
const H = escB.esperados_handoff;
const grillaB = construirGrilla(escB);
const con = calcular(legacy, escB, grillaB, true);
const sin = calcular(legacy, escB, grillaB, false);

const choquesTop = (r) => deLegacy(r.choquesTop).map((p) => ({ ...p, bloque: p.bloques.map((x) => x.bloque).join(", ") }));
const vista = (c) => ({ estado: deLegacy(c.estado), resumen: deLegacy(c.resumen), choquesTop: choquesTop(c.resumen) });

comprobar("G-04 fotografía con mejora local (PF1)", con.pf1, H["G-04"].pf1);
comprobar("G-05 fotografía sin mejora local (PF1)", sin.pf1, H["G-05"].pf1);
comprobar("G-06 estado y resumen con mejora local", vista(con), {
  estado: H["G-06"].estado, resumen: H["G-06"].resumen, choquesTop: H["G-06"].choquesTop });
comprobar("G-07 estado y resumen sin mejora local", vista(sin), {
  estado: H["G-07"].estado, resumen: H["G-07"].resumen, choquesTop: H["G-07"].choquesTop });
comprobar("G-08 FO", { conMejora: deLegacy(con.razones), sinMejora: deLegacy(sin.razones) }, H["G-08"]);

const g09 = H["G-09"], g10 = H["G-10"];
comprobar("G-09 sugerencias sin reubicar (5 primeras)",
  sugerencias(legacy, con, g09.paralelo, g09.bloqueDesde, false).slice(0, 5), g09.primeras);
comprobar("G-10 sugerencias reubicando (5 primeras)",
  sugerencias(legacy, con, g10.paralelo, g10.bloqueDesde, true).slice(0, 5), g10.primeras);

const g11 = H["G-11"], m = g11.mover;
const grillaMovida = moverEnGrilla(escB, grillaB, m.paralelo, m.desde, m.hasta, m.sala);
const con11 = calcular(legacy, escB, grillaMovida, true);
const sin11 = calcular(legacy, escB, grillaMovida, false);
comprobar("G-11 verificación completa tras mover", {
  conMejora: { ...deLegacy(con11.resumen), foTotal: con11.razones.foTotal },
  sinMejora: deLegacy(sin11.resumen),
  deltaAlumnosConChoqueContraG06: con11.resumen.alumnosConChoque - con.resumen.alumnosConChoque,
}, { conMejora: g11.conMejora, sinMejora: g11.sinMejora, deltaAlumnosConChoqueContraG06: g11.deltaAlumnosConChoqueContraG06 });

const g12 = H["G-12"];
const combinaciones = g12.combinaciones.map((c) => {
  const r = deLegacy(legacy.pfCombinaciones_(con.catalogo, aLegacy(legacy, c.asignaturas)));
  return { total: r.total, sinChoque: r.sinChoque, mejores: (r.mejores || []).map((x) => x.paralelos),
           minimoChoques: r.minChoques, combinacionesConMinimo: r.conMinimo,
           siempreChocan: r.siempreChocan, sinEstaSePuede: r.sinEstaSePuede };
});
const sl = g12.salasLibres;
const libres = deLegacy(legacy.pfSalasLibres_(con.grilla, legacy.pfFilaDeBloque_(con.grilla, sl.idBloque), -1, sl.estudiantes, con.cfg));
comprobar("G-12 combinaciones y salas libres",
  { combinaciones, salasLibres: libres.map((s) => ({ nombre: s.nombre, cabe: s.cabe })) },
  { combinaciones: g12.combinaciones.map(({ asignaturas, ...resto }) => resto), salasLibres: sl.esperado });

// ---------------------------------------------------------------------------------------------
// 3. Resultados esperados para las pruebas de backend/tests/. Solo se escriben si todo calzó.
// ---------------------------------------------------------------------------------------------
if (fallas) {
  console.log(`\n${fallas} comprobación(es) con diferencias. No se escriben los resultados esperados.`);
  process.exit(1);
}
const carpeta = path.join(RAIZ, "fixtures", "esperados");
fs.mkdirSync(carpeta, { recursive: true });
// JSON con un caso por línea: cada clave de primer nivel en su línea y, si es una lista, un
// elemento por línea. Es más compacto que con sangría y deja diffs legibles.
function serializar(datos) {
  const partes = Object.entries(datos).map(([clave, valor]) => {
    const v = Array.isArray(valor) ? `[\n${valor.map((x) => "  " + JSON.stringify(x)).join(",\n")}\n ]` : JSON.stringify(valor);
    return ` ${JSON.stringify(clave)}: ${v}`;
  });
  return `{\n${partes.join(",\n")}\n}\n`;
}
function escribir(nombre, datos) {
  const ruta = path.join(carpeta, nombre);
  fs.writeFileSync(ruta, serializar(datos), "utf8");
  console.log(`Escrito ${path.relative(RAIZ, ruta)} (${Math.round(fs.statSync(ruta).size / 1024)} KB)`);
}
console.log("");
escribir("unidades.json", esperadosUnidades(legacy));
escribir("escenario-B.json", esperadosEscenario(legacy, escB, H["G-11"].mover));
escribir("variantes-B.json", { _origen: "PF_Todo.gs sobre variantes del escenario B (tools/paridad/esperados.mjs › esperadosVariantes)", variantes: esperadosVariantes(legacy, escB) });
// El escenario demo no tiene valores del HANDOFF con que compararse: solo se calculan sus esperados.
const rutaDemo = path.join(RAIZ, "fixtures", "escenario-demo", "escenario.json");
if (fs.existsSync(rutaDemo)) escribir("escenario-demo.json", esperadosDemo(legacy, JSON.parse(fs.readFileSync(rutaDemo, "utf8"))));
console.log("\nTodo calza.");
process.exit(0);
