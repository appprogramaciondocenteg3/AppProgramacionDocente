#!/usr/bin/env bash
# Deja la app y el túnel en pie si no lo están (no reinicia lo que ya corre). Lo corre cron al
# encender la máquina y cada 10 minutos, por si algo se cayó. Muestra la URL pública.
source "$(dirname "$0")/comun.sh"
exec >> "$LOG_ACTUALIZAR" 2>&1 < /dev/null || true
if [ ! -f "$INTERFAZ_DIR/index.html" ] || [ ! -x "$VENV/bin/python" ]; then
  "$DEPLOY_DIR/actualizar.sh" --forzar > /dev/null  # actualizar.sh ya escribe en el registro
fi
iniciar_app
iniciar_tunel
