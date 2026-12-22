# Respaldo · Respaldo de los escenarios y de las bases

- **Tipo:** Operación. **Carril:** Operación. **Módulo:** `deploy/`.
- **Depende de:** Despliegue, BD1.
- **Lee antes:** `deploy/README.md` y `deploy/CLAUDE.md`; «Qué dejó» de Despliegue y de BD1; specs/despliegue, pregunta 3; specs/escenario, pregunta 7.

## Encargo

**Por qué existe.** El respaldo quedó como pregunta al cerrar el Despliegue (specs/despliegue, pregunta 3) y frena la primera carga real. Ninguna sesión lo tenía.

**Qué hace.**

- Un script en `deploy/` que respalda la carpeta de los escenarios y las bases de `BD_RUTA` (`datos.db` y, cuando exista, `app.db`).
- Las bases se copian con `Connection.backup` o `VACUUM INTO`. **No** copiando el archivo: con WAL, la copia puede quedar a medias.
- Decide, en el SPEC, dónde queda el respaldo, cada cuánto corre y cuántos se conservan. La máquina es compartida, sin `sudo` ni paquetes del sistema, y el `crontab` solo se toca con `deploy/instalar-cron.sh`.
- Responde specs/escenario, pregunta 7: cuánto se conservan los archivos de escenario y quién los borra.
- Extiende a las bases la regla de `deploy/CLAUDE.md` de no copiar, mostrar enteros ni subir los archivos de datos, y pone `chmod 700` donde queden los respaldos.
- Una forma de comprobar que un respaldo se puede restaurar.

**Fuera de alcance.** Subir respaldos fuera del servidor: tendrían datos reales, y eso lo decide el equipo.

**Cierre.** Con datos inventados: el script respalda escenarios y bases mientras el servidor escribe, y lo respaldado se restaura y se lee.
