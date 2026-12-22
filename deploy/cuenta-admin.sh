#!/usr/bin/env bash
# Crea la primera cuenta de administrador, o recupera el acceso si se olvidó la contraseña. Pide el
# correo y la contraseña, que no se ve ni queda en el historial. La app puede estar corriendo.
source "$(dirname "$0")/comun.sh"
[ -x "$VENV/bin/python" ] || { decir "ERROR: falta instalar el backend; corre deploy/iniciar.sh."; exit 1; }
cd "$REPO_DIR/backend"
BD_RUTA="$BD_RUTA" exec "$VENV/bin/python" -m app.cuentas "$@"  # los argumentos pasan para que los rechace
