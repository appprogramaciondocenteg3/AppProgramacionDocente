#!/usr/bin/env bash
# Apaga solo la app y el túnel de este proyecto (por su pidfile y su puerto). Cron los vuelve a
# levantar en 10 minutos, salvo que se quite con deploy/instalar-cron.sh --quitar.
source "$(dirname "$0")/comun.sh"
detener_tunel
detener_app
decir "App y túnel detenidos."
