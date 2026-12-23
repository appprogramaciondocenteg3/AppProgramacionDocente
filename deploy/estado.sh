#!/usr/bin/env bash
# Muestra qué versión corre, si la app y el túnel están en pie y la URL pública.
source "$(dirname "$0")/comun.sh"
cd "$REPO_DIR"
echo "Versión:      $(git log -1 --format='%h %s (%cd)' --date=format:'%Y-%m-%d %H:%M')"
git fetch --quiet origin "$RAMA" 2>/dev/null && \
  echo "En GitHub:    $(git rev-list --count HEAD.."origin/$RAMA") commit(s) nuevos en $RAMA sin publicar"
if vivo "$PID_APP" "--port $PUERTO" && app_responde; then echo "App:          en pie (127.0.0.1:$PUERTO)";
else echo "App:          CAÍDA (mira $LOG_APP)"; fi
if [ "$TUNEL" != "1" ]; then echo "Túnel:        desactivado (TUNEL=0)";
elif vivo "$PID_TUNEL" "localhost:$PUERTO"; then echo "Túnel:        en pie";
else echo "Túnel:        CAÍDO (mira $LOG_TUNEL)"; fi
echo "URL pública:  $(cat "$ARCHIVO_URL" 2>/dev/null || echo '(sin túnel)')"
echo "Próxima act.: cada 12 h (crontab -l para ver la hora); ahora: deploy/actualizar.sh"
echo "Respaldo:     $(respaldo_py estado)"
echo "Registro:     tail -n 30 $LOG_ACTUALIZAR"
