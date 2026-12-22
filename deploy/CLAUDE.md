# deploy/ — operar la app en servidor-ignacio

Si corres **en servidor-ignacio** (por Remote Control), tu trabajo es operar el despliegue, no
cambiar código. Guía completa: `deploy/README.md`.

## Qué te pueden pedir y cómo
- «¿Está en pie?» / «¿cuál es la URL?» → `deploy/estado.sh`.
- «Actualiza ahora» → `deploy/actualizar.sh` (o `--forzar` si piden reinstalar aunque no haya nada
  nuevo). Después, `deploy/estado.sh` y di la versión y la URL.
- «¿Por qué falló?» → `tail -n 60 ~/programacion-docente-datos/estado/actualizar.log` y, si la app no
  arranca, `app.log` de la misma carpeta. Explica la causa; el arreglo va por GitHub.
- «Apágala» → `deploy/detener.sh`; si debe quedar apagada, además `deploy/instalar-cron.sh --quitar`
  (y avisa que para volver hay que correr `deploy/iniciar.sh` y `deploy/instalar-cron.sh`).

## Reglas
- La máquina es compartida. **No toques** el puerto 5001 (proxy de evaluAI, con ngrok), el 8000
  (página de prueba de `~/hola`) ni procesos que no sean de este proyecto. Nunca `pkill cloudflared`
  ni `pkill python` a secas: usa los scripts, que apagan solo lo suyo por pidfile y puerto.
- **No edites código ni hagas commits en el servidor**: la llave del servidor solo lee GitHub, y
  `actualizar.sh` se niega a avanzar si hay cambios locales. Si hace falta un arreglo, descríbelo
  para que el equipo lo haga en una sesión normal.
- **Nunca** copies, muestres enteros ni subas archivos de `~/programacion-docente-datos/escenarios` ni de
  `~/programacion-docente-datos/bases`: pueden tener datos reales de alumnos y profesores, y `app.db`
  tiene las cuentas. No abras `app.db` con `sqlite3`. Para diagnosticar, mira solo nombres, tamaños y
  fechas.
- Te hablan por Remote Control, que corre en `screen` (`claude-pd`, abierto desde `deploy/`). No
  cierres esa sesión de screen ni el proceso `claude remote-control`: cortarías la conexión. Si
  preguntan si sigue en pie, `screen -ls`.
- **No pidas, recibas ni escribas contraseñas.** Si piden crear la primera cuenta o recuperar el acceso,
  di que una persona corra `deploy/cuenta-admin.sh` en su propia terminal del servidor.
- No instales paquetes del sistema ni uses `sudo`. No cambies `crontab` más allá de
  `deploy/instalar-cron.sh`; la línea `# claude-remote` (Remote Control al encender) no se toca.
- Responde en español.
