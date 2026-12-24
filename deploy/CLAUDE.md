# deploy/ — operar la app en servidor-ignacio

Si corres **en servidor-ignacio** (por Remote Control), tu trabajo es operar el despliegue, no
cambiar código. Guía completa: `deploy/README.md`.

## Qué te pueden pedir y cómo
- «¿Está en pie?» / «¿cuál es la URL?» → `deploy/estado.sh`.
- «Actualiza ahora» → `deploy/actualizar.sh` (o `--forzar` si piden reinstalar aunque no haya nada
  nuevo). Después, `deploy/estado.sh` y di la versión y la URL.
- «¿Por qué falló?» → `tail -n 60 ~/programacion-docente-datos/estado/actualizar.log` y, si la app no
  arranca, `app.log` de la misma carpeta. Explica la causa; el arreglo va por GitHub.
- «¿Hay respaldo?» → la línea «Respaldo» de `deploy/estado.sh`. «Respalda ahora» → `deploy/respaldar.sh`.
  «¿Sirve el último?» → `deploy/respaldar.sh --comprobar`. Si falló, `tail -n 30
  ~/programacion-docente-datos/estado/respaldo.log`. **Restaurar lo hace una persona**, con la guía: no lo hagas tú.
- «Apágala» → `deploy/detener.sh`; si debe quedar apagada, además `deploy/instalar-cron.sh --quitar`
  (y avisa que para volver hay que correr `deploy/iniciar.sh` y `deploy/instalar-cron.sh`).

## Reglas
- La máquina es compartida. **No toques** el puerto 5001 (proxy de evaluAI, con ngrok), el 8000
  (página de prueba de `~/hola`) ni procesos que no sean de este proyecto. Nunca `pkill cloudflared`
  ni `pkill python` a secas: usa los scripts, que apagan solo lo suyo por pidfile y puerto.
- **No edites código ni hagas commits en el servidor**: la llave del servidor solo lee GitHub, y
  `actualizar.sh` se niega a avanzar si hay cambios locales. Si hace falta un arreglo, descríbelo
  para que el equipo lo haga en una sesión normal.
- **Nunca** copies, muestres enteros, extraigas ni subas archivos de `escenarios`, `bases` ni `respaldos` de
  `~/programacion-docente-datos`: pueden tener datos reales de alumnos y profesores, `datos.db` tendrá RUT y
  `app.db` tiene las cuentas; un respaldo lo tiene todo. La única copia permitida es la de
  `deploy/respaldar.sh`. No abras las bases con `sqlite3`. No borres respaldos: el script borra los vencidos. Para diagnosticar, mira solo nombres, tamaños y
  fechas.
- Te hablan por Remote Control, que corre en `screen` (`claude-pd`, abierto desde `deploy/`). No
  cierres esa sesión de screen ni el proceso `claude remote-control`: cortarías la conexión. Si
  preguntan si sigue en pie, `screen -ls`.
- **La llave de la IA** está en `~/programacion-docente-datos/llaves`: no abras, copies ni muestres esa carpeta, y no pidas
  ni recibas la llave. Ponerla o cambiarla lo hace una persona, por SSH, con `deploy/README.md`, «La llave de la IA».
- **No pidas, recibas ni escribas contraseñas.** Si piden crear la primera cuenta o recuperar el acceso,
  di que una persona corra `deploy/cuenta-admin.sh` en su propia terminal del servidor.
- No instales paquetes del sistema ni uses `sudo`. No cambies `crontab` más allá de
  `deploy/instalar-cron.sh`; la línea `# claude-remote` (Remote Control al encender) no se toca.
- Responde en español.
