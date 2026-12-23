# SPEC · Respaldo de los escenarios y de las bases

## Encargo
- Funcionalidad y responsable: respaldar, comprobar y restaurar los datos del servidor. Sofía.
- Sesión: Respaldo (`docs/sesiones/respaldo.md`), tipo operación.
- Usuario y situación: quien opera el servidor. Un archivo se borró o se dañó, y hay que volver a como estaba ayer sin perder lo demás.
- Estado: acordada en lo que decide el equipo (Sofía, 2026-12-23); lo marcado [PROP] espera la revisión.

## Comportamiento actual y cambio solicitado
La app antigua vivía en Google Sheets, que guarda el historial de versiones solo: no hay función que portar. En el servidor, hasta hoy, nada respalda `~/programacion-docente-datos/escenarios` ni `bases` (`app.db`, `datos.db`), y eso frena la primera carga real (specs/despliegue, pregunta 3).

**Fuera de esta entrega:** llevar respaldos fuera del servidor (decisión del equipo), borrar escenarios desde la app y restaurar con un botón.

## Decisiones

| Tema | Decisión | Quién |
|---|---|---|
| Cada cuánto | Una vez al día, a las 03:47, antes de la actualización de las 04:17. Se puede perder hasta un día de trabajo | Equipo (Sofía), 2026-12-23 |
| Cuántos | Los de 30 días. Al cumplirlos se borran | Equipo (Sofía), 2026-12-23 |
| specs/escenario, pregunta 7 | Los escenarios se conservan hasta que un administrador los borre desde la app. Ningún script los borra. Esa función todavía no existe | Equipo (Sofía), 2026-12-23 |
| Dónde | `~/programacion-docente-datos/respaldos` (`RESPALDOS_DIR`), nunca dentro del repositorio. Carpeta 700, archivos 600 | [PROP] |
| Excepción al plazo | El último respaldo completo no se borra aunque pase de 30 días. Si el respaldo lleva tiempo fallando, borrarlo dejaría el servidor sin ninguno | [PROP] |
| Restaurar | A una carpeta nueva. Ponerla en uso son pasos a mano, con la app detenida (`deploy/README.md`) | [PROP] |

**Lo que no cubre:** los respaldos están en el mismo disco. Sirven si se borra o se daña un archivo, no si se pierde la máquina (pregunta 1).

**Datos personales:** un dato borrado de la app, también un RUT (V-26), sigue en los respaldos hasta 30 días más.

## Datos e interfaces
`deploy/respaldo.py` usa solo la biblioteca estándar y no importa `app`: funciona aunque la app no arranque. Lee `ESCENARIOS_DIR`, `BD_RUTA`, `RESPALDOS_DIR` y `RESPALDOS_DIAS`, que le pasa `deploy/respaldar.sh`.

Un respaldo es `respaldo-AAAA-MM-DD-HHMMSS.tar.gz`, con la hora del servidor:

- `escenarios/<id>.json`: cada archivo tal cual. La app los reemplaza con `os.replace`, así que una lectura siempre ve una versión entera. Los `.tmp` no se copian.
- `bases/<nombre>`: **toda** base de `BD_RUTA`, sin nombrarlas: los `*.db` y cualquier otro archivo con la cabecera de SQLite. Se copian con `Connection.backup`, que incluye lo que está en el `-wal`. La copia queda en un solo archivo, y debe pasar `integrity_check` y `foreign_key_check`.
- `manifiesto.json`: `formato` (1), `creado`, `archivos` (tamaño y sha256 de cada uno) y `fallas`.

Se arma en una carpeta temporal de `RESPALDOS_DIR` y aparece con un cambio de nombre: no queda ninguno a medias. Lo que dejó un proceso que murió se borra en la corrida siguiente.

## Reglas
1. (Obligatoria) Si `BD_RUTA` no está definida, no existe o está vacía, se respaldan los escenarios y no es un error.
2. (Obligatoria) Si un archivo falla, se respalda lo demás, el nombre termina en `-incompleto.tar.gz`, `fallas` dice cuál y el script sale con error. Un escenario que no es JSON válido se copia igual y cuenta como falla; una base dañada no se copia.
3. (Obligatoria) Los mensajes y el registro dicen cantidades, nombres de archivo, tamaños y fechas, nunca contenido.
4. (Obligatoria) Después de crear un respaldo se comprueba: se extrae, calzan los archivos y sus sha256, los JSON se leen y las bases pasan las dos revisiones.
5. (Obligatoria) Restaurar se niega si la carpeta de destino tiene algo o está dentro del repositorio.
6. (Obligatoria) Se cambian las carpetas enteras, no archivos sueltos: un `-wal` anterior junto a una base restaurada la dañaría.

## Criterios de aceptación
1. Dada la app escribiendo escenarios y cuentas, cuando corre el respaldo, entonces termina completo, y lo restaurado lo leen el almacén de escenarios y las dos bases de la app.
2. Dada una base con otro nombre en `BD_RUTA`, entonces también se respalda.
3. Dado un servidor sin `BD_RUTA`, entonces el respaldo tiene los escenarios y sale bien.
4. Dada una base dañada, entonces lo demás se respalda, el nombre dice `-incompleto` y la salida es de error.
5. Dado un respaldo alterado o cortado, cuando se comprueba, entonces la salida es de error.
6. Dado un respaldo de 30 días y otro de 29, cuando se crea uno nuevo, entonces solo se borra el primero.
7. **Caso límite:** dado un único respaldo completo de 40 días y uno nuevo incompleto, entonces el de 40 días se conserva.
8. Dada una carpeta de destino con archivos, cuando se restaura, entonces se niega y no cambia nada.

## Verificación de punta a punta
Con un `HOME` temporal y datos inventados: el sitio con uvicorn, una cuenta y un escenario; `deploy/respaldar.sh` mientras se escribe; borrar los datos; restaurar siguiendo la guía; entrar con la misma cuenta y abrir el mismo escenario.

## Preguntas
1. (Equipo) ¿Se guarda una copia fuera del servidor, y dónde? Tendría datos reales. No frena la primera carga si el equipo acepta el riesgo de perder la máquina.
2. (Equipo) ¿Qué sesión hace la función para que un administrador vea y borre escenarios? Hoy la API no los lista ni los borra. Mientras tanto se acumulan: 1,6 MB cada uno con una réplica usual, hasta 15 MB con 200.

## Entrega
- Pruebas: `backend/tests/test_respaldo.py` (11): los criterios 1 a 8, los permisos y el comando.
- De punta a punta, hecha el 2026-12-23 en el contenedor con los scripts reales, `TUNEL=0` y un `crontab` falso: tres respaldos mientras se importaban unos 20 escenarios por segundo, los tres completos (39, 63 y 87 escenarios); restaurado con los pasos de la guía, se entró con la misma cuenta y se abrió el mismo escenario. `instalar-cron.sh` dos veces no duplica y `--quitar` conserva la tarea ajena.
- `shellcheck`: solo los avisos que ya tenían los demás scripts.
- **Sin comprobar:** servidor-ignacio, y el tamaño y la duración con datos del porte real.
- Revisión: pendiente.
