# 2026-12-17 · Equipo · claude/friendly-ptolemy-jhqbvw (Despliegue: instalación en servidor-ignacio)
Solo cambian `deploy/README.md`, `deploy/CLAUDE.md` y la ficha de la sesión Despliegue; el código no cambia.
- Hecho:
  - **Instalada la app en servidor-ignacio** siguiendo `deploy/README.md`: deploy key de solo lectura, clon de `main`, `iniciar.sh` (app y túnel en pie) e `instalar-cron.sh`.
  - **Claude Code con Remote Control** en `screen` (el servidor no tiene `tmux` ni hay `sudo`), abierto desde `deploy/`, con *spawn mode* same-dir y una tarea `@reboot` para que vuelva tras un reinicio.
  - **Guía corregida con lo que se encontró:** Node 18 en el servidor (se instala el 22 con nvm sin cambiar el de la cuenta), cuenta `research` compartida, `screen` en lugar de `tmux` y cómo salir de él. Se arregló un párrafo roto del paso 1.
- Verificado: en el servidor, `deploy/estado.sh` mostró la app y el túnel en pie con la versión `c8d74a2`; la URL pública cargó la app desde fuera; `crontab -l` con las cuatro tareas; `screen -ls` con `claude-pd (Detached)`.
- Sigue: probar una actualización real cuando se una algo a `main` (a las 04:17 o 16:17, o «actualiza ahora» desde la sesión del servidor).
- Bloqueado: nada. Sin comprobar: que todo vuelva solo tras un reinicio de la máquina (el servidor pide uno).
