#!/usr/bin/env bash
# Agrega (o quita, con --quitar) las tareas de cron del despliegue, sin tocar las demás del usuario:
#   - al encender la máquina y cada 10 minutos: iniciar.sh (levanta lo que esté caído)
#   - cada 12 horas (04:17 y 16:17): actualizar.sh (solo si hay commits nuevos)
#   - cada día a las 03:47, antes de actualizar: respaldar.sh (escenarios y bases)
source "$(dirname "$0")/comun.sh"
MARCA="# programacion-docente"
ACTUALES="$(crontab -l 2>/dev/null | grep -vF "$MARCA" || true)"
if [ "${1:-}" = "--quitar" ]; then
  printf '%s\n' "$ACTUALES" | crontab -
  decir "Tareas de cron quitadas."
  exit 0
fi
{
  printf '%s\n' "$ACTUALES" | sed '/^$/d'
  echo "@reboot sleep 30 && $DEPLOY_DIR/iniciar.sh $MARCA"
  echo "*/10 * * * * $DEPLOY_DIR/iniciar.sh $MARCA"
  echo "17 4,16 * * * $DEPLOY_DIR/actualizar.sh > /dev/null 2>&1 $MARCA"
  echo "47 3 * * * $DEPLOY_DIR/respaldar.sh > /dev/null 2>&1 $MARCA"
} | crontab -
decir "Tareas de cron instaladas:"
crontab -l | grep -F "$MARCA"
