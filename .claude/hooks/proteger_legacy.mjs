// Hook de Claude Code (PreToolUse): impide editar o crear archivos dentro de legacy/.
//
// Recibe por stdin el JSON de la herramienta. Si el archivo está en legacy/, termina con
// código 2 y el mensaje vuelve a Claude como motivo del bloqueo.
// Falla cerrado: si la entrada no se puede leer o algo falla, también termina con código 2.
// El comando de .claude/settings.json bloquea además si Node no existe o el script no corre.
import path from "node:path";

function bloquear(mensaje) {
  process.stderr.write(mensaje + "\n");
  process.exit(2);
}

function revisar(entrada) {
  const datos = JSON.parse(entrada);
  const herramienta = datos.tool_input || {};
  const ruta = herramienta.file_path || herramienta.notebook_path || "";
  if (!ruta) return;
  const raiz = path.resolve(process.env.CLAUDE_PROJECT_DIR || datos.cwd || process.cwd());
  let relativa = path.relative(raiz, path.resolve(datos.cwd || raiz, ruta));
  // Windows y macOS no distinguen mayúsculas en las rutas: «Legacy/» es la misma carpeta.
  if (process.platform === "win32" || process.platform === "darwin") relativa = relativa.toLowerCase();
  if (relativa.split(/[\\/]/)[0] === "legacy") {
    bloquear("legacy/ es de solo lectura: es la referencia del comportamiento actual. " +
             "Escribe el código nuevo en backend/ o frontend/.");
  }
}

let entrada = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (trozo) => { entrada += trozo; });
process.stdin.on("error", (e) => bloquear(`Hook proteger_legacy: no pude leer la entrada (${e.message}); bloqueo por precaución.`));
process.stdin.on("end", () => {
  try {
    revisar(entrada);
  } catch (e) {
    bloquear(`Hook proteger_legacy: no pude revisar la ruta (${e.message}); bloqueo por precaución.`);
  }
  process.exit(0);
});
