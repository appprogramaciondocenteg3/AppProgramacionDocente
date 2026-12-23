# Respaldo · Respaldo de los escenarios y de las bases

- **Tipo:** Operación. **Carril:** Operación. **Módulo:** `deploy/`.
- **Depende de:** Despliegue, hecha.
- **Lee antes:** `deploy/README.md` y `deploy/CLAUDE.md`; «Qué dejó» de Despliegue y, si ya están en `main`, de la 13d («Para la Respaldo») y de la BD1; specs/despliegue, pregunta 3; specs/escenario, pregunta 7.

## Encargo

**Por qué existe.** El respaldo quedó como pregunta al cerrar el Despliegue (specs/despliegue, pregunta 3) y frena la primera carga real. Ninguna sesión lo tenía. No espera a la base histórica: los escenarios se respaldan primero, y las bases se suman cuando existan.

**Qué hace.**

- Un script en `deploy/` que respalda la carpeta de los escenarios y **toda base que haya en `BD_RUTA`**, sin nombrarlas una por una: `app.db` la crea la 13d y `datos.db`, la BD1, y cualquiera de las dos puede entrar antes o después que esta sesión. Si la carpeta o la variable todavía no existen, el script sigue con los escenarios.
- Las bases se copian con `Connection.backup` o `VACUUM INTO`. **No** copiando el archivo: con WAL, la copia puede quedar a medias.
- Decide, en el SPEC, dónde queda el respaldo, cada cuánto corre y cuántos se conservan. La máquina es compartida, sin `sudo` ni paquetes del sistema, y el `crontab` solo se toca con `deploy/instalar-cron.sh`.
- Responde specs/escenario, pregunta 7: cuánto se conservan los archivos de escenario y quién los borra.
- Extiende a los respaldos, y a las bases, la regla de `deploy/CLAUDE.md` de no copiar, mostrar enteros ni subir los archivos de datos, y pone `chmod 700` donde queden los respaldos.
- Una forma de comprobar que un respaldo se puede restaurar.

**Desde el 2026-12-22:** `datos.db` llevará el RUT de los alumnos (V-26) y `app.db`, las cuentas (13d). Los respaldos se cuidan igual que las bases, y se borran al cumplir su plazo.

**Fuera de alcance.** Subir respaldos fuera del servidor: tendrían datos reales, y eso lo decide el equipo.

**Cierre.** Con datos inventados: el script respalda los escenarios (y las bases, si existen) mientras el servidor escribe, y lo respaldado se restaura y se lee.

## Qué dejó

Hecha (2026-12-23, Sofía; SPEC en `specs/respaldo/`). No toca el motor, `backend/app` ni `frontend/`.

- **Decidido por el equipo (Sofía):** un respaldo diario a las 03:47, que se conserva 30 días. Con eso queda respondida specs/despliegue, pregunta 3. **specs/escenario, pregunta 7:** los escenarios se conservan hasta que un administrador los borre desde la app; ningún script los borra.
- **`deploy/respaldar.sh`** y **`deploy/respaldo.py`** (biblioteca estándar, sin importar `app`): crea, comprueba (`--comprobar`) y restaura en una carpeta nueva (`--restaurar`). Entra toda base que haya en `BD_RUTA`, sin nombrarla. Cada respaldo se comprueba antes de borrar los vencidos.
- Quedan en `~/programacion-docente-datos/respaldos` (`RESPALDOS_DIR`), **en el mismo disco**: no cubren la pérdida de la máquina.
- `deploy/estado.sh` muestra el último y avisa si está atrasado o incompleto. Nadie recibe un aviso si falla.
- La guía (`deploy/README.md`, «Respaldos») dice cómo restaurar. `deploy/CLAUDE.md` extiende a los respaldos la regla de no copiar, mostrar ni subir.
- **Al publicar hay que correr una vez `deploy/instalar-cron.sh && deploy/respaldar.sh` en el servidor:** la actualización automática no agrega la tarea de cron.
- **Corregido en la revisión (2026-12-23):** `RESPALDOS_DIR` la crea `respaldo.py` y no `comun.sh`, para que una carpeta imposible no deje la app caída. Un archivo raro ya no frena el respaldo; una base con claves sin destino se copia igual, con falla; una base sin tablas o un enlace roto cuentan como falla. La guía de restaurar cambió en los pasos 1 a 4 y dice cómo volver atrás. Dejó las preguntas 3 y 4 del SPEC, que decide el equipo.
- Verificado con datos inventados mientras la app escribía (SPEC, «Entrega»). Sin comprobar en el servidor real.

## Para las siguientes

- **Para la BD2 y la BD3:** una base nueva en `BD_RUTA` se respalda sola. Si se llama `*.db` o tiene la cabecera de SQLite, no hay que tocar `deploy/`. Debe pasar `foreign_key_check`; si no, el respaldo queda como incompleto.
- **Para la BD2:** un RUT borrado de `datos.db` sigue en los respaldos hasta 30 días.
- **Para la planificación:** falta una sesión para que un administrador vea y borre escenarios: hoy la API no los lista ni los borra. En `PREGUNTAS.md` quedan respondidas SPEC escenario 7 y SPEC despliegue 3. Antes del primer dato real falta correr en el servidor el comando de arriba y ver el respaldo en `deploy/estado.sh`.

## Preguntas que deja

- SPEC respaldo 1 (equipo): ¿se guarda una copia fuera del servidor, y dónde? Tendría datos reales. No frena ninguna sesión.
- SPEC respaldo 2 (equipo): ¿qué sesión hace la función para ver y borrar escenarios? No frena ninguna.
