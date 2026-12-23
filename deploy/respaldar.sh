#!/usr/bin/env bash
# Respalda los escenarios y todas las bases, con la app corriendo (lo corre cron cada día a las 03:47).
#   deploy/respaldar.sh                                      crea un respaldo, lo comprueba y borra los vencidos
#   deploy/respaldar.sh --comprobar [archivo]                comprueba el último, o el que se diga
#   deploy/respaldar.sh --restaurar <archivo> <carpeta>      lo deja en una carpeta nueva; no toca los datos en uso
# Registro: $ESTADO_DIR/respaldo.log. Sale con error si algo no quedó respaldado.
source "$(dirname "$0")/comun.sh"

case "${1:-}" in
  "") set -- crear ;;
  --comprobar) shift; set -- comprobar "$@" ;;
  --restaurar) shift; set -- restaurar "$@" ;;
  *) set -- uso ;;
esac

exec 9> "$CANDADO_RESPALDO"
flock -w 600 9 || { decir "ERROR: hay otro respaldo corriendo hace más de 10 minutos." | tee -a "$LOG_RESPALDO"; exit 1; }
decir "Respaldo: $1" >> "$LOG_RESPALDO"
respaldo_py "$@" 2>&1 | tee -a "$LOG_RESPALDO"  # con pipefail, sale con el resultado de Python
