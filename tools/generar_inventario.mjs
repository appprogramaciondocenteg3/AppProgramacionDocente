// Genera docs/INVENTARIO.md recorriendo las funciones del código antiguo.
// Uso: node tools/generar_inventario.mjs legacy/apps-script-2026-12-07 [docs/INVENTARIO.md]
// Sin el segundo argumento escribe en la salida estándar. Con él, escribe el archivo en UTF-8
// (evita la redirección «>» de PowerShell 5.1, que guarda en UTF-16).
// Sobrescribe los estados: úsalo solo si cambia legacy/.
import fs from "node:fs";
import path from "node:path";

const [, , carpeta, salida] = process.argv;
if (!carpeta) {
  process.stderr.write("Uso: node tools/generar_inventario.mjs <carpeta de legacy> [archivo de salida]\n");
  process.exit(1);
}

// En la copia de legacy/ del 2026-12-07, «Código.gs» quedó guardado como «C├│digo.gs» (UTF-8 leído
// como CP437). legacy/ no se edita, así que se acepta también ese nombre.
const ALIAS = { "Código.gs": ["Código.gs", "C├│digo.gs"] };
function rutaDe(nombre) {
  for (const n of ALIAS[nombre] || [nombre]) {
    const p = path.join(carpeta, n);
    if (fs.existsSync(p)) return p;
  }
  throw new Error(`No encuentro ${nombre} en ${carpeta}`);
}

const PLAT = /SpreadsheetApp|CacheService|PropertiesService|LockService|HtmlService|ScriptApp|Utilities\.|\.getRange\(|\.getSheetByName|google\.script|Logger\.|\.toast\(|getUi\(/;

function funcs(nombre) {
  const lineas = fs.readFileSync(rutaDe(nombre), "utf8").split("\n");
  const idx = [];
  lineas.forEach((l, i) => {
    const m = /^function\s+([A-Za-z0-9_$]+)\s*\(/.exec(l);
    if (m) idx.push([i + 1, m[1]]);
  });
  return idx.map(([n, name], k) => {
    const sig = k + 1 < idx.length ? idx[k + 1][0] : lineas.length + 1;
    return [n, name, PLAT.test(lineas.slice(n - 1, sig - 1).join("\n"))];
  });
}

const MODS = [[16, "PF_Indice"], [613, "PF_Metricas"], [852, "PF_Recursos"], [1098, "PF_Delta"], [1890, "PF_Marcas"],
  [2124, "PF_Io"], [4294, "PF_Mover"], [4653, "PF_Nuevo"], [4874, "PF_Congelar"], [4919, "PF_ResumenHorarios"],
  [5018, "PF_App (servidor)"], [5637, "PF_Tests"], [6480, "PF_Panel.html (cliente del panel)"], [1e9, null]];
const FOTO = new Set(["pfCursosPorAlumno_", "pfConstruirFotografia_", "pfAsignarAlumno_", "pfBacktrack_", "pfBusquedaLocal_", "pfRandom_", "pfMascara_"]);
const NORMALIZACION = new Set(["pfNormalizarDia_", "pfNormalizarParalelo_", "pfCursoDesdeParalelo_", "pfEsExterno_", "pfNormalizarCurso_"]);
const AZAR = new Set(["pfRandom_", "pfBarajar_"]);
const DIAG = /Combinac|Reparto|RevisarHoras|ChoquesPrincipales|Horas|Diagnostico|Peores|Conflictivos/i;
const DEST_POR_MOD = {
  "PF_Indice": "backend/motor/dominio/catalogo.py", "PF_Metricas": "backend/motor/dominio/metricas.py", "PF_Recursos": "backend/motor/dominio/recursos.py",
  "PF_Delta": "backend/motor/dominio/movimientos.py", "PF_Marcas": "backend/motor/dominio/diagnosticos.py", "PF_Io": "backend/motor/dominio/fotografia_io.py",
  "PF_Mover": "backend/motor/dominio/cambios.py", "PF_Nuevo": "backend/motor/dominio/cambios.py", "PF_Congelar": "—",
  "PF_ResumenHorarios": "backend/motor/dominio/exportar.py", "PF_App (servidor)": "backend/app/http/ (API) y backend/motor/aplicacion/casos_uso/", "PF_Tests": "backend/tests/",
  "PF_Panel.html (cliente del panel)": "—",
};
// Citas al HANDOFF v2 por identificador estable (R-, V-, B-, G-), nunca por número de sección.
const HANDOFF = {
  "PF_Indice": "R-NOR, R-CAT, R-FOT", "PF_Metricas": "R-MET", "PF_Recursos": "R-PRO, R-MOV-04, R-MOV-07",
  "PF_Delta": "R-MOV, R-DIA", "PF_Marcas": "V-05 (componente C)", "PF_Io": "R-FOT, R-VIG, R-GUA", "PF_Mover": "R-MOV, R-EDI",
  "PF_Nuevo": "R-ASG", "PF_Congelar": "R-EXP-03", "PF_ResumenHorarios": "R-EXP-03", "PF_App (servidor)": "R-VIG-03, R-GUA",
  "PF_Tests": "G-01 a G-12", "PF_Panel.html (cliente del panel)": "V-05 (componente B)",
};
// Funciones de cálculo de PF_App.html: regla del HANDOFF que implementan.
const HANDOFF_APP = {
  choquesDeMalla: "R-DIA-02", choquesDeMallaTodos: "R-DIA-02", chocanEntre: "R-DIA-02", textoChoqueMalla: "R-DIA-02",
  fueraDePlanilla: "R-DIA-07", tipoFuera: "R-DIA-07", sugerenciasSalasPropias: "R-DIA-05",
  conflictosDeProfesores: "R-DIA-03", profesoresAsig: "R-DIA-03", conflictosProfesorAsig: "R-DIA-03",
  clasesMoviblesDeSala: "R-DIA-06", sugerenciasDistribucion: "R-DIA-06", sobrecupoTotal: "R-DIA-06",
  solicitudesA3: "R-DIA-04", marcasA3Cambiadas: "R-EDI-04", tablaHorarios: "R-EXP-01", audienciasTabla: "R-EXP-01",
  carrerasTabla: "R-EXP-01", codigoTabla: "R-EXP-01", semanaComoTabla: "R-EXP-02", moverEnGrilla: "R-MOV-08",
  celdasCambiadas: "R-GUA-03", horasFaltantes: "R-ASG-01", estimarAgregar: "R-ASG-03", simularAgregar: "R-ASG-03",
  grillaConClase: "R-ASG-03", simularCompleto: "R-MOV-06", simularDestino: "R-MOV-06", repartirDeNuevo: "R-MOV-09",
  filasPrediccion: "R-FOT-02", paralelosSinHorario: "R-ASG-02",
};

const fila = (orig, n, name, mod, dest, hand, estado) => `| \`${name}\` | ${orig}:${n} | ${mod} | ${dest} | ${hand} | ${estado} |`;

const rows = new Map();
for (const [n, name, plat] of funcs("PF_Todo.gs")) {
  let mod = "PF_Todo (cabecera)";
  for (let k = 0; k + 1 < MODS.length; k++) if (MODS[k][0] <= n && n < MODS[k + 1][0]) { mod = MODS[k][1]; break; }
  let dest = DEST_POR_MOD[mod] ?? "—", estado = "pendiente";
  if (mod === "PF_Indice" && FOTO.has(name)) dest = "backend/motor/dominio/fotografia.py";
  if (NORMALIZACION.has(name)) dest = "backend/motor/dominio/normalizacion.py";
  if (AZAR.has(name)) dest = "backend/motor/dominio/azar.py";
  if (["PF_Delta", "PF_Io", "PF_Marcas"].includes(mod) && DIAG.test(name) && !plat) dest = "backend/motor/dominio/diagnosticos.py";
  if (mod === "PF_Io" && !plat && dest.endsWith("fotografia_io.py")) {
    if (/Huella|Hash|Origen|RevisarFoto|Meta|Sello/.test(name)) dest = "backend/motor/dominio/vigencia.py";
    else if (/Resumen|Filas/.test(name)) dest = "backend/motor/dominio/resumen.py";
    else if (/Codificar|Decodificar|Fotograf|Estimaci|Replicas|MejoraLocal/.test(name)) dest = "backend/motor/dominio/fotografia.py";
    else dest = "backend/motor/dominio/ (revisar destino)";
  }
  if (name === "pfConfigPorDefecto") dest = "backend/motor/dominio/config.py";
  if (/Fmt|Miles/.test(name)) dest = "backend/motor/dominio/formato.py";
  if (plat) { dest = "—"; estado = "no migrar (plataforma Sheets)"; }
  if (mod === "PF_Congelar") { dest = "—"; estado = "no migrar (plataforma Sheets)"; }
  if (mod === "PF_Tests") estado = "portar como pruebas";
  if (mod.startsWith("PF_Panel")) estado = "decisión pendiente (V-05)";
  if (mod === "PF_Marcas" && !DIAG.test(name) && !plat) estado = "revisar (marcas en la hoja → capa visual)";
  if (!rows.has(mod)) rows.set(mod, []);
  rows.get(mod).push(fila("PF_Todo.gs", n, name, mod, dest, HANDOFF[mod] ?? "", estado));
}

const app = [];
for (const [n, name, plat] of funcs("PF_App.html")) {
  const logica = name in HANDOFF_APP;
  let dest, est;
  if (logica) { dest = "backend/motor/dominio/ (diagnosticos.py, cambios.py o exportar.py)"; est = "pendiente"; }
  else { dest = "frontend/ (componente o servicio de interfaz)"; est = "pendiente (UI)"; }
  if (plat && !logica) est = "pendiente (UI; reemplazar llamada al servidor por la API)";
  app.push(fila("PF_App.html", n, name, "PF_App.html (cliente)", dest, HANDOFF_APP[name] ?? "R-UI", est));
}

const OTROS = [
  ["Prediccion.gs", "backend/motor/dominio/prediccion.py", "V-04 (componente D)", "decisión pendiente (V-04)"],
  ["ParametrosPrediccion.gs", "frontend/ (si se migra la predicción)", "V-04 (componente D)", "decisión pendiente (V-04)"],
  ["evaluar_fo.gs", "backend/motor/dominio/fo.py", "R-MET-06, V-12 (componente E)", "decisión pendiente (V-05, V-12)"],
  ["ConfiguracionFO.html", "—", "V-05 (componente E)", "decisión pendiente (V-05)"],
  ["copiarCursosAProfes.gs", "—", "V-05 (componente F)", "decisión pendiente (V-05)"],
  ["test.gs", "fixtures/ o archivo importable", "V-05 (componente G)", "decisión pendiente (V-05)"],
  ["DebugHorario.gs", "—", "HANDOFF v2, «Componentes actuales y alcance» (H)", "no migrar (fórmula de la planilla)"],
  ["Código.gs", "—", "HANDOFF v2, «Componentes actuales y alcance» (H); V-06 (I)", "no migrar (fórmula de la planilla / interruptor externo)"],
  ["menu.gs", "—", "HANDOFF v2, «Componentes actuales y alcance»", "no migrar (menús de Sheets)"],
  ["Dialogos.gs", "—", "—", "no migrar (diálogos de Sheets)"],
];
const otros = [];
for (const [f, dest, hand, est] of OTROS) {
  const fs_ = funcs(f);
  if (!fs_.length) otros.push(`| (archivo completo) | ${f} | ${f} | ${dest} | ${hand} | ${est} |`);
  for (const [n, name] of fs_) otros.push(fila(f, n, name, f, dest, hand, est));
}

const estadoDe = (r) => { const c = r.split("|"); return c[c.length - 2]; };
const cuenta = (rs, s) => rs.filter((r) => estadoDe(r).includes(s)).length;
const todas = [...[...rows.values()].flat(), ...app, ...otros];
const cab = "| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |\n|---|---|---|---|---|---|";

let texto = `# INVENTARIO — funciones del código antiguo y su destino

Lista de control de la migración. Cada fila es una función de \`legacy/apps-script-2026-12-07/\`.
**Borrador generado automáticamente** el 2026-12-09 con un script que recorre el código: el destino y el estado son
una propuesta inicial que el equipo debe revisar. Nada aquí está confirmado por Ignacio.

## Cómo se usa

- Antes de portar una función: lee su original (archivo:línea), las reglas del HANDOFF que cita la fila y esta fila.
- La columna HANDOFF cita por identificador estable (R-xxx-nn, V-nn, B-nn, G-nn; un prefijo como \`R-MOV\` abarca
  todas sus reglas) o, sin identificador, por «HANDOFF v2, título de la sección». Nunca por número de sección.
- Al terminar, cambia el estado. Una función no está «con paridad» hasta que su prueba compara
  contra los resultados del código antiguo (\`tools/paridad/\`).
- Si una función se divide, se fusiona o cambia de destino, anótalo en la fila.
- Las tarjetas del tablero (GitHub Projects) son funcionalidades; cada SPEC cita las filas que cubre.

**Estados:** \`pendiente\` → \`portada\` → \`probada\` → \`con paridad\` · \`no migrar (…)\` · \`decisión pendiente (…)\` · \`portar como pruebas\`

**Cómo se clasificó (heurística):**
- Una función que usa SpreadsheetApp, CacheService, PropertiesService, LockService, HtmlService, \`getRange\`,
  \`google.script\` u otras APIs de Apps Script quedó como «no migrar (plataforma Sheets)». Revisa las que mezclan
  lógica con lectura de hojas: la lógica sí se migra (por ejemplo, partes de \`pfRegenerarFotografia_\` o \`pfGuardarTodoApp\`).
- En \`PF_App.html\`, las funciones que calculan algo (diagnósticos, cambios, exportaciones) van al motor; el resto es interfaz.

## Resumen

| | Funciones |
|---|---|
| Total | ${todas.length} |
| Pendiente (motor o API) | ${todas.filter((r) => estadoDe(r).trim() === "pendiente").length} |
| Pendiente (interfaz) | ${todas.filter((r) => estadoDe(r).includes("pendiente (UI")).length} |
| No migrar | ${cuenta(todas, "no migrar")} |
| Decisión pendiente | ${cuenta(todas, "decisión pendiente")} |
| Portar como pruebas | ${cuenta(todas, "portar como pruebas")} |

`;
for (const [mod, rs] of rows) texto += `## PF_Todo.gs › ${mod}\n\n${cab}\n${rs.join("\n")}\n\n`;
texto += `## PF_App.html (cliente de la app)\n\n${cab}\n${app.join("\n")}\n\n`;
texto += `## Otros archivos\n\n${cab}\n${otros.join("\n")}\n`;

if (salida) fs.writeFileSync(salida, texto, "utf8");
else process.stdout.write(texto);
