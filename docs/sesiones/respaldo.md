# Respaldo · Respaldo de los escenarios y de las bases

- **Tipo:** Operación. **Carril:** Operación. **Módulo:** `deploy/`.
- **Depende de:** Despliegue, hecha.
- **Lee antes:** `deploy/README.md` y `deploy/CLAUDE.md`; «Qué dejó» de Despliegue y, si ya está hecha, de la BD1; specs/despliegue, pregunta 3; specs/escenario, pregunta 7.

## Encargo

**Por qué existe.** El respaldo quedó como pregunta al cerrar el Despliegue (specs/despliegue, pregunta 3) y frena la primera carga real. Ninguna sesión lo tenía. No espera a la base histórica: los escenarios se respaldan primero, y las bases se suman cuando existan.

**Qué hace.**

- Un script en `deploy/` que respalda la carpeta de los escenarios. Si la BD1 ya está hecha, también las bases de `BD_RUTA` (`datos.db` y, cuando exista, `app.db`); si no, las agrega la BD1.
- Las bases se copian con `Connection.backup` o `VACUUM INTO`. **No** copiando el archivo: con WAL, la copia puede quedar a medias.
- Decide, en el SPEC, dónde queda el respaldo, cada cuánto corre y cuántos se conservan. La máquina es compartida, sin `sudo` ni paquetes del sistema, y el `crontab` solo se toca con `deploy/instalar-cron.sh`.
- Responde specs/escenario, pregunta 7: cuánto se conservan los archivos de escenario y quién los borra.
- Extiende a los respaldos, y a las bases, la regla de `deploy/CLAUDE.md` de no copiar, mostrar enteros ni subir los archivos de datos, y pone `chmod 700` donde queden los respaldos.
- Una forma de comprobar que un respaldo se puede restaurar.

**Desde el 2026-12-22:** `datos.db` llevará el RUT de los alumnos (V-26) y `app.db`, las cuentas (13d). Los respaldos se cuidan igual que las bases, y se borran al cumplir su plazo.

**Fuera de alcance.** Subir respaldos fuera del servidor: tendrían datos reales, y eso lo decide el equipo.

**Cierre.** Con datos inventados: el script respalda los escenarios (y las bases, si existen) mientras el servidor escribe, y lo respaldado se restaura y se lee.
