"""Hook de Claude Code: impide editar o crear archivos dentro de legacy/.

Recibe por stdin el JSON de la herramienta. Si el archivo está en legacy/,
termina con código 2 y el mensaje vuelve a Claude como motivo del bloqueo.
"""
import json
import os
import sys

sys.stderr.reconfigure(encoding="utf-8")  # en Windows la consola no usa UTF-8 por defecto

datos = json.load(sys.stdin)
ruta = (datos.get("tool_input") or {}).get("file_path") or (datos.get("tool_input") or {}).get("notebook_path") or ""
raiz = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
relativa = os.path.relpath(os.path.abspath(ruta), os.path.abspath(raiz)) if ruta else ""

if relativa == "legacy" or relativa.startswith("legacy" + os.sep):
    print("legacy/ es de solo lectura: es la referencia del comportamiento actual. "
          "Escribe el código nuevo en backend/ o frontend/.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
