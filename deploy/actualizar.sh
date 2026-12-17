#!/usr/bin/env bash
# Trae lo nuevo de GitHub, compila y reinicia la app. El túnel no se toca: la URL sigue igual.
#   deploy/actualizar.sh            solo si hay commits nuevos en la rama (lo corre cron cada 12 h)
#   deploy/actualizar.sh --forzar   reinstala, compila y reinicia aunque no haya nada nuevo
# Si algo falla, la versión anterior sigue en pie. Registro: $ESTADO_DIR/actualizar.log
source "$(dirname "$0")/comun.sh"

FORZAR=0
[ "${1:-}" = "--forzar" ] && FORZAR=1

exec > >(tee -a "$LOG_ACTUALIZAR") 2>&1
exec 9> "$CANDADO"
flock -n 9 || { decir "Ya hay una actualización corriendo; no hago nada."; exit 0; }

cd "$REPO_DIR"
decir "Buscando cambios en origin/$RAMA…"
git fetch --quiet origin "$RAMA"
ANTES="$(git rev-parse HEAD)"
NUEVO="$(git rev-parse "origin/$RAMA")"

if [ "$ANTES" = "$NUEVO" ] && [ "$FORZAR" = "0" ] && [ -f "$INTERFAZ_DIR/index.html" ]; then
  decir "Al día ($(git log -1 --format='%h %s'))."
  exit 0
fi

if [ "$ANTES" != "$NUEVO" ]; then
  if ! git merge --ff-only --quiet "origin/$RAMA"; then
    decir "ERROR: hay cambios locales en el servidor que chocan con GitHub. No actualizo."
    decir "Revisa con: git -C $REPO_DIR status  (el servidor no debería tener cambios propios)."
    exit 1
  fi
  decir "Código: ${ANTES:0:7} → ${NUEVO:0:7}"
fi

construir() {
  # Cada paso con «|| return 1»: dentro de «if ! construir» bash no aplica set -e.
  decir "Instalando el backend…"
  [ -x "$VENV/bin/python" ] || python3 -m venv "$VENV" || return 1
  "$VENV/bin/python" -m pip install --quiet --upgrade pip || return 1
  "$VENV/bin/python" -m pip install --quiet -e "$REPO_DIR/backend" || return 1
  decir "Compilando la interfaz…"
  if ! node_sirve; then
    decir "ERROR: hace falta Node 22 o más nuevo y hay $(node --version 2>/dev/null || echo 'ninguno'). Ver deploy/README.md, paso 1."
    return 1
  fi
  (cd "$REPO_DIR/frontend" && npm ci --no-audit --no-fund --loglevel=error && npm run build -- --progress=false) || return 1
  [ -f "$REPO_DIR/frontend/dist/frontend/browser/index.html" ] || return 1
  # Cambio atómico de carpeta: la app nunca sirve una interfaz a medio copiar.
  rm -rf "$INTERFAZ_DIR.nueva"
  cp -R "$REPO_DIR/frontend/dist/frontend/browser" "$INTERFAZ_DIR.nueva" || return 1
  rm -rf "$INTERFAZ_DIR.vieja"
  if [ -d "$INTERFAZ_DIR" ]; then mv "$INTERFAZ_DIR" "$INTERFAZ_DIR.vieja" || return 1; fi
  mv "$INTERFAZ_DIR.nueva" "$INTERFAZ_DIR" || return 1
}

volver_atras() {
  decir "Vuelvo a la versión anterior (${ANTES:0:7})."
  git reset --quiet --hard "$ANTES"
  if [ -d "$INTERFAZ_DIR.vieja" ]; then rm -rf "$INTERFAZ_DIR"; mv "$INTERFAZ_DIR.vieja" "$INTERFAZ_DIR"; fi
  "$VENV/bin/python" -m pip install --quiet -e "$REPO_DIR/backend" || true
  detener_app; iniciar_app || true
}

if ! construir; then
  decir "ERROR: falló la instalación o la compilación."
  [ "$ANTES" != "$NUEVO" ] && git reset --quiet --hard "$ANTES"
  decir "La app sigue con la versión que tenía. Nada cambió para los usuarios."
  exit 1
fi

detener_app
if ! iniciar_app; then
  [ "$ANTES" != "$NUEVO" ] && volver_atras
  exit 1
fi
iniciar_tunel || true
decir "Listo: $(git log -1 --format='%h %s')"
if [ -f "$ARCHIVO_URL" ]; then decir "URL: $(cat "$ARCHIVO_URL")"; fi
