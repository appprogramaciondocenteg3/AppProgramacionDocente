# shellcheck shell=bash disable=SC2034,SC1091
# Funciones comunes de los scripts de deploy/. Se carga con `source`; no se ejecuta solo.
set -euo pipefail

DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$DEPLOY_DIR/.." && pwd)"

PUERTO=8080
RAMA=main
ESCENARIOS_DIR="$HOME/programacion-docente-datos/escenarios"
BD_RUTA="$HOME/programacion-docente-datos/bases"
RESPALDOS_DIR="$HOME/programacion-docente-datos/respaldos"
RESPALDOS_DIAS=30
ESTADO_DIR="$HOME/programacion-docente-datos/estado"
TUNEL=1
NODE_VERSION=22
# La IA de consultas (specs/historico-ia): el archivo de la llave, el modelo, el tope y los precios, en dólares.
IA_LLAVE="$HOME/programacion-docente-datos/llaves/claude.txt"
IA_MODELO=claude-haiku-5-5
IA_ESFUERZO=medium
IA_TOPE_USD=10
IA_PRECIO_ENTRADA=0.10
IA_PRECIO_SALIDA=0.50
if [ -f "$DEPLOY_DIR/config.env" ]; then
  source "$DEPLOY_DIR/config.env"
fi

# Cron corre con un PATH mínimo: agrega donde suelen quedar node, npm y cloudflared.
export PATH="$HOME/.local/bin:$HOME/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
# Node de nvm, sin cambiar el Node por defecto de la cuenta (servidor-ignacio trae el 18, y la
# cuenta es compartida): se usa NODE_VERSION solo dentro de estos scripts.
if [ -s "$HOME/.nvm/nvm.sh" ]; then
  set +u; source "$HOME/.nvm/nvm.sh"; nvm use --silent "$NODE_VERSION" >/dev/null 2>&1 || true; set -u
fi

# Angular 22 pide Node 22 o más nuevo.
node_sirve() {
  local mayor
  mayor="$(node -p 'process.versions.node.split(".")[0]' 2>/dev/null || echo 0)"
  [ "$mayor" -ge 22 ]
}

VENV="$REPO_DIR/backend/.venv"
INTERFAZ_DIR="$ESTADO_DIR/interfaz"
LOG_APP="$ESTADO_DIR/app.log"
LOG_TUNEL="$ESTADO_DIR/tunel.log"
LOG_ACTUALIZAR="$ESTADO_DIR/actualizar.log"
PID_APP="$ESTADO_DIR/app.pid"
PID_TUNEL="$ESTADO_DIR/tunel.pid"
ARCHIVO_URL="$ESTADO_DIR/url.txt"
CANDADO="$ESTADO_DIR/actualizar.lock"
LOG_RESPALDO="$ESTADO_DIR/respaldo.log"
CANDADO_RESPALDO="$ESTADO_DIR/respaldo.lock"

# RESPALDOS_DIR la crea respaldo.py: aquí, si no se puede crear, tampoco arrancaría la app.
mkdir -p "$ESTADO_DIR" "$ESCENARIOS_DIR" "$BD_RUTA"
chmod 700 "$ESCENARIOS_DIR" "$BD_RUTA"

decir() { echo "[$(date '+%Y-%m-%d %H:%M:%S')] $*"; }

# Corre el proceso del pidfile y su línea de comando contiene el texto dado (nunca se toca un
# proceso ajeno: el túnel de evaluAI, la página de prueba del puerto 8000…).
vivo() {
  local archivo="$1" texto="$2" pid
  [ -f "$archivo" ] || return 1
  pid="$(cat "$archivo")"
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null && grep -qF -- "$texto" <<< "$(tr '\0' ' ' < "/proc/$pid/cmdline")"
}

detener_pid() {
  local archivo="$1" texto="$2" pid
  if vivo "$archivo" "$texto"; then
    pid="$(cat "$archivo")"
    kill "$pid" 2>/dev/null || true
    for _ in $(seq 1 20); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
    kill -9 "$pid" 2>/dev/null || true
  fi
  rm -f "$archivo"
}

# Con el Python del sistema y no el del backend: respalda aunque la instalación esté rota.
respaldo_py() {
  ESCENARIOS_DIR="$ESCENARIOS_DIR" BD_RUTA="$BD_RUTA" RESPALDOS_DIR="$RESPALDOS_DIR" RESPALDOS_DIAS="$RESPALDOS_DIAS" \
    python3 "$DEPLOY_DIR/respaldo.py" "$@"
}

app_responde() { curl -fsS --max-time 5 "http://127.0.0.1:$PUERTO/api/salud" >/dev/null 2>&1; }

puerto_ocupado() { grep -qE "127\.0\.0\.1:$PUERTO\b|\*:$PUERTO\b|0\.0\.0\.0:$PUERTO\b|\[::\]:$PUERTO\b" <<< "$(ss -tln 2>/dev/null)"; }

iniciar_app() {
  if vivo "$PID_APP" "--port $PUERTO"; then return 0; fi
  if puerto_ocupado; then
    decir "ERROR: el puerto $PUERTO lo usa otro programa. Cambia PUERTO en deploy/config.env."
    return 1
  fi
  [ -f "$INTERFAZ_DIR/index.html" ] || { decir "ERROR: falta la interfaz compilada; corre deploy/actualizar.sh --forzar."; return 1; }
  # --no-proxy-headers: sin él, uvicorn cree en X-Forwarded-For y deja en app.log la dirección de cada persona.
  (
    cd "$REPO_DIR/backend"
    INTERFAZ_DIR="$INTERFAZ_DIR" ESCENARIOS_DIR="$ESCENARIOS_DIR" BD_RUTA="$BD_RUTA" \
      IA_LLAVE="$IA_LLAVE" IA_MODELO="$IA_MODELO" IA_ESFUERZO="$IA_ESFUERZO" IA_TOPE_USD="$IA_TOPE_USD" \
      IA_PRECIO_ENTRADA="$IA_PRECIO_ENTRADA" IA_PRECIO_SALIDA="$IA_PRECIO_SALIDA" \
      nohup "$VENV/bin/python" -m uvicorn app.sitio:sitio --host 127.0.0.1 --port "$PUERTO" --no-proxy-headers \
      >> "$LOG_APP" 2>&1 9>&- &  # 9>&-: sin heredar el candado de actualizar.sh
    echo $! > "$PID_APP"
  )
  for _ in $(seq 1 30); do
    app_responde && { decir "App en pie en 127.0.0.1:$PUERTO."; return 0; }
    vivo "$PID_APP" "--port $PUERTO" || break
    sleep 1
  done
  decir "ERROR: la app no arrancó. Últimas líneas de $LOG_APP:"
  tail -n 5 "$LOG_APP"
  return 1
}

detener_app() { detener_pid "$PID_APP" "--port $PUERTO"; }

iniciar_tunel() {
  [ "$TUNEL" = "1" ] || return 0
  if vivo "$PID_TUNEL" "localhost:$PUERTO"; then return 0; fi
  : > "$LOG_TUNEL"
  nohup cloudflared tunnel --no-autoupdate --url "http://localhost:$PUERTO" >> "$LOG_TUNEL" 2>&1 9>&- &
  echo $! > "$PID_TUNEL"
  for _ in $(seq 1 30); do
    if grep -qo "https://[a-z0-9-]*\.trycloudflare\.com" "$LOG_TUNEL"; then
      grep -o "https://[a-z0-9-]*\.trycloudflare\.com" "$LOG_TUNEL" | head -1 > "$ARCHIVO_URL"
      decir "Túnel abierto: $(cat "$ARCHIVO_URL")"
      return 0
    fi
    sleep 1
  done
  decir "ERROR: el túnel no dio una URL en 30 s. Mira $LOG_TUNEL."
  return 1
}

detener_tunel() { detener_pid "$PID_TUNEL" "localhost:$PUERTO"; rm -f "$ARCHIVO_URL"; }
